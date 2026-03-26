import os
import zipfile
import uuid
import shutil
import socket
import json
import time
import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras import layers
from tensorflow.keras.mixed_precision import set_global_policy
from tensorflow.keras.applications import MobileNetV2
import platform
import multiprocessing
import math 
from app.ml.train_progress import (
    should_stop,
    clear_stop,
    init_progress,
    update_step,
    update_epoch,
    TRAIN_PROGRESS,
    _lock
)
from app.ml.model_validator import validate_dataset
from app.ml.batch_guard import get_safe_batch_size
from app.ml.train_logger import save_training_log
from app.config import BASEDIR, MODEL_DIR
from app.ml.train_progress import update_eta
from tensorflow.keras.callbacks import Callback
from tensorflow.keras.callbacks import ModelCheckpoint
from app.ml.train_state import save_state, load_state, clear_state
from app.ml.train_progress import should_pause

from app.ml.yolo_trainer import train_yolo_model
from app.ml.model_validator import validate_yolo_dataset

BASE_TRAIN_DIR = "training"
# ---------------- GPU SETUP ----------------
gpus = tf.config.list_physical_devices("GPU")
if gpus:
    try:
        for gpu in gpus:
            tf.config.experimental.set_memory_growth(gpu, True)
    except RuntimeError:
        pass

# ---------------- CALLBACKS ----------------
class PauseTrainingCallback(tf.keras.callbacks.Callback):
    def __init__(self, job_id):
        self.job_id = job_id

    def on_train_batch_begin(self, batch, logs=None):
        while should_pause(self.job_id):
            time.sleep(1)  # ⏸ safe pause


#---------------------------------------------------
class TimeEstimatorCallback(tf.keras.callbacks.Callback):
    def __init__(self, job_id):
        self.job_id = job_id
        self.last_time = None
        self.step_times = []

    def on_train_batch_end(self, batch, logs=None):
        now = time.time()

        if self.last_time is None:
            self.last_time = now
            return

        duration = now - self.last_time
        self.last_time = now

        self.step_times.append(duration)
        
        #-----------add new step time
        if len(self.step_times) < 10:
            return  #  wait for stability

        # smooth over last 20 steps
        if len(self.step_times) > 20:
            self.step_times.pop(0)

        avg_step_time = sum(self.step_times) / len(self.step_times)

        #  ETA updated AFTER step update
        update_eta(self.job_id, avg_step_time)
#----------------------------------------
class EpochTracker(tf.keras.callbacks.Callback):
    def __init__(self, job_id):
        self.job_id = job_id

    def on_epoch_end(self, epoch, logs=None):
        update_epoch(self.job_id, epoch)

#----------------------------------------------------
class SaveStateCallback(tf.keras.callbacks.Callback):
    def __init__(
        self,
        job_id,
        batch_size,
        total_epochs,
        zip1_path,
        zip2_path,
        model_name,
        job_ckpt_dir,
        model_type
    ):
        self.job_id = job_id
        self.batch_size = batch_size
        self.total_epochs = total_epochs
        self.zip1_path = zip1_path
        self.zip2_path = zip2_path
        self.model_name = model_name
        self.job_ckpt_dir = job_ckpt_dir

    def on_epoch_end(self, epoch, logs=None):
        ckpt_path = os.path.join(
            self.job_ckpt_dir, f"model_epoch_{epoch + 1}.keras"
        )


        save_state({
            "job_id": self.job_id,
            "epoch": epoch + 1,
            "last_checkpoint": ckpt_path,
            "batch_size": self.batch_size,
            "total_epochs": self.total_epochs,
            "zip1_path": self.zip1_path,
            "zip2_path": self.zip2_path,
            "model_name": self.model_name,
            "model_type":self.model_type
        })

#----------------------------------------------------- add steps 
class StepTracker(Callback):
    def __init__(self, job_id, steps_per_epoch):
        self.job_id = job_id
        self.steps_per_epoch = steps_per_epoch
        self.current_step = 0

    def on_train_batch_end(self, batch, logs=None):
        self.current_step = batch + 1
        update_step(
            self.job_id,
            self.current_step
        )

#----------------------------------------------------

class StopTrainingCallback(tf.keras.callbacks.Callback):
    def __init__(self, job_id):
        self.job_id = job_id

    def on_train_batch_end(self, batch, logs=None):
        if should_stop(self.job_id):
            self.model.stop_training = True
            with _lock:
                p = TRAIN_PROGRESS.get(self.job_id)
                if p:
                    p["status"] = "stopped"
                    p["stopped"] = True
                    p["eta_ready"] = False

#-----------------------------------
def train_model(job_id, user_uuid, zip1_path, zip2_path, epochs, batch_size, model_name,model_type='auto'):
    safe_bs = get_safe_batch_size(batch_size)
    batch_size = min(batch_size, safe_bs)
    
    # ================= JOB-SPECIFIC DIRS =================
    job_ckpt_dir = os.path.join(BASE_TRAIN_DIR, "checkpoints", job_id)
    os.makedirs(job_ckpt_dir, exist_ok=True)



    MAX_EPOCHS = 500
    DEFAULT_EPOCHS = 30
    if epochs <= 0:
        epochs = DEFAULT_EPOCHS
    elif epochs > MAX_EPOCHS:
        epochs = MAX_EPOCHS

    temp_extract = os.path.join(BASEDIR, "tmp", f"train_{uuid.uuid4().hex}")
    os.makedirs(temp_extract, exist_ok=True)

    try:
        # extract zips
        with zipfile.ZipFile(zip1_path, "r") as z1:
            z1.extractall(temp_extract)
        with zipfile.ZipFile(zip2_path, "r") as z2:
            z2.extractall(temp_extract)

        train_dir = temp_extract
        #--------------------
        init_progress(
            job_id=job_id,
            total_epochs=epochs,
            steps_per_epoch=1,
            dataloader={
                "batch_size": batch_size
            },
        )       
        #----------------------
        with _lock:
            TRAIN_PROGRESS[job_id]["phase"] = "validating_dataset"

        validate_dataset(train_dir, batch_size)

        # auto epoch tuning
        num_images = sum(
            1
            for root, _, files in os.walk(train_dir)
            for f in files
            if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".webp"))
        )

        # MODEL SELECTION BASED ON DATASET SIZE
        USE_YOLO = (model_type == "yolo")
        if USE_YOLO:
            print("Yolo model selected by user.")
            
            validate_yolo_dataset(train_dir)
            return train_yolo_model(
                job_id=job_id,
                train_dir=train_dir,
                epochs=epochs,
                batch_size=batch_size,
                model_name=model_name
            )
        if model_type == "custom_cnn":
            USE_MOBILENET = False
            print("Custom CNN selected by user.")
        elif model_type == "mobilenet":
            USE_MOBILENET = True
            print("MobileNetV2 selected by user.")   
        else:
            USE_MOBILENET = num_images >= 5000
        

        USE_MIXED_PRECISION = (
            tf.config.list_physical_devices("GPU")
            and USE_MOBILENET
            and num_images >= 10000
        )

        if USE_MIXED_PRECISION:
            from tensorflow.keras.mixed_precision import set_global_policy
            set_global_policy("mixed_float16")
            print("✅ Mixed precision ENABLED (MobileNet + large dataset)")
        else:
            print("❌ Mixed precision DISABLED (numerical safety)")
        # ==============================================================

        if USE_MOBILENET:
            batch_size = min(batch_size, 16)   #  VERY IMPORTANT


        if num_images < 500:
            epochs = min(epochs, 20)
        elif num_images < 2000:
            epochs = min(epochs, 40)
        else:
            epochs = min(epochs, 80)


        # data generators
        datagen = ImageDataGenerator(
            rescale=1/255.0,
            validation_split=0.2,
            rotation_range=15,
            zoom_range=0.15,
            width_shift_range=0.05,
            height_shift_range=0.05,
            horizontal_flip=True,
        )

        train_gen = datagen.flow_from_directory(
            train_dir,
            target_size=(224, 224),
            batch_size=batch_size,
            subset="training",
            class_mode="categorical",
            shuffle=True

        )
        #-------------------- both
        from collections import Counter

        counter = Counter(train_gen.classes)
        total = sum(counter.values())

        class_weight = {
            cls: total / (len(counter) * count)
            for cls, count in counter.items()
        }
        
        val_gen = datagen.flow_from_directory(
            train_dir,
            target_size=(224, 224),
            batch_size=batch_size,
            subset="validation",
            class_mode="categorical",
            shuffle=False

        )
        #--------------------------------
        # Preload first batch to reduce initial delay
        try:
            _ = next(iter(train_gen))  # forces generator to prepare first batch
        except Exception as e:
            print("Warning: failed to preload first batch:", e)

        # ================= RESUME FROM CHECKPOINT =================
        state = load_state(job_id)
        resume_epoch = 0
        model = None

        if state:
            ckpt = state.get("last_checkpoint")
            resume_epoch = state.get("epoch", 0)

            if (
                state.get("job_id") == job_id
                and ckpt
                and os.path.exists(ckpt)
            ):
                print(f"Resuming training from checkpoint: {ckpt}")
                model = tf.keras.models.load_model(ckpt)

        # =========================================================
        steps_per_epoch = max(1, math.ceil(train_gen.samples / batch_size))
        validation_steps = max(1, math.ceil(val_gen.samples / batch_size))
        with _lock:
            TRAIN_PROGRESS[job_id]["steps_per_epoch"] = steps_per_epoch
        
        with _lock:
            TRAIN_PROGRESS[job_id]["dataloader"].update({
                "train_samples": train_gen.samples,
                "val_samples": val_gen.samples,
            })
        
        #-------------------------------------
        if resume_epoch > 0:
            with _lock:
                TRAIN_PROGRESS[job_id]["current_epoch"] = resume_epoch

        #----------------------------------mark training status
        with _lock:
            TRAIN_PROGRESS[job_id]["status"] = "training"


        if should_stop(job_id):
            TRAIN_PROGRESS[job_id]["status"] = "stopped"
            clear_stop(job_id)
            return None, None


        #-------------------------------------------------------  model
        if model is None:
            inputs = layers.Input(shape=(224, 224, 3))

            if USE_MOBILENET:
                # =============================
                # MobileNetV2 (FROM SCRATCH)
                # =============================
                base_model = MobileNetV2(
                    input_shape=(224, 224, 3),
                    include_top=False,
                    weights="imagenet" 
                )

                base_model.trainable = False # this
                x = base_model(inputs, training=False)
                x = layers.GlobalAveragePooling2D()(x)

            else:
                # =============================
                # Custom CNN
                # =============================
                def conv_block(x, filters):
                    x = layers.Conv2D(
                        filters, 3, padding="same",
                        kernel_initializer="he_normal",
                        use_bias=False
                    )(x)
                    x = layers.BatchNormalization()(x)
                    x = layers.Activation("relu")(x)
                    x = layers.MaxPooling2D()(x)
                    return x

                x = conv_block(inputs, 32)
                x = conv_block(x, 64)
                x = conv_block(x, 128)
                x = conv_block(x, 256)
                x = layers.GlobalAveragePooling2D()(x)


            # COMMON CLASSIFIER HEAD (FOR BOTH)
            x = layers.Dense(256, kernel_initializer="he_normal")(x)
            x = layers.BatchNormalization()(x)
            x = layers.Activation("relu")(x)
            x = layers.Dropout(0.25)(x)


            logits = layers.Dense(
                train_gen.num_classes,
                activation=None,
                kernel_initializer="glorot_uniform",
                dtype="float32"
            )(x)

            outputs = layers.Activation("softmax", dtype="float32")(logits)

            model = tf.keras.Model(inputs, outputs)

            model.compile(
                optimizer=tf.keras.optimizers.Adam(1e-4),
                loss=tf.keras.losses.CategoricalCrossentropy(label_smoothing=0.0),
                metrics=["accuracy"]
            )

        if model is None:
            raise RuntimeError(" Model creation failed — model is None")

        model.summary()
        model_complexity = model.count_params()


    #---------------------------------------------------------   
        checkpoint_cb = ModelCheckpoint(
            filepath=os.path.join(job_ckpt_dir, "model_epoch_{epoch}.keras"),

            save_weights_only=False,
            # save_best_only=False, # both
            save_best_only=True,
            monitor="val_loss",
            
            include_optimizer=True
        )

        #------------------------------- callbacks
        callbacks = [
            StepTracker(job_id, steps_per_epoch),
            TimeEstimatorCallback(job_id),
            PauseTrainingCallback(job_id),
            StopTrainingCallback(job_id),
            SaveStateCallback(job_id, batch_size, epochs, zip1_path, zip2_path, model_name,job_ckpt_dir,model_type), 
            EpochTracker(job_id),
            checkpoint_cb,
            tf.keras.callbacks.ReduceLROnPlateau(
                monitor="val_loss", factor=0.3, patience=10, min_lr=1e-6
            ),
            #---------------------- both model
            tf.keras.callbacks.EarlyStopping(
                monitor="val_loss",
                patience=8,
                restore_best_weights=True
            )

        ]

        #-----------------------------------------
        if platform.system() == "Windows":
            workers = 1
            use_multiprocessing = False
        else:
            workers = min(4, multiprocessing.cpu_count())
            use_multiprocessing = True
            
        #------------------------- imbalance classes
        max_count = max(counter.values())
        min_count = min(counter.values())

        if max_count / min_count >= 1.5:
            class_weight = {
                cls: total / (len(counter) * count)
                for cls, count in counter.items()
            }
        else:
            class_weight = None

        #------------------------
        history = model.fit(
            train_gen,
            validation_data=val_gen,
            epochs=epochs,
            batch_size=batch_size,
            initial_epoch=resume_epoch,
            steps_per_epoch=steps_per_epoch,
            validation_steps=validation_steps,
            callbacks=callbacks,
            class_weight=class_weight,
            workers=workers,
            use_multiprocessing=use_multiprocessing
        )


        if should_stop(job_id):
            TRAIN_PROGRESS[job_id]["status"] = "stopped"
            clear_stop(job_id)
            return None, None

#--------------------------------epoch will now remain accurate even if stopped early
        with _lock:
            p = TRAIN_PROGRESS.get(job_id)
            if p:
                p["status"] = "completed"
                p["progress"] = 1.0
                p["current_epoch"] = p.get("total_epochs", p.get("current_epoch", 0))
                p["eta_ready"] = False

        os.makedirs(MODEL_DIR, exist_ok=True)
        clear_stop(job_id)

        final_name = f"{model_name}_{job_id}.h5"
        save_path = os.path.join(MODEL_DIR, final_name)

        best_model_path = checkpoint_cb.filepath.replace("{epoch}", str(history.epoch[-1] + 1))

        if os.path.exists(best_model_path):
            model = tf.keras.models.load_model(best_model_path)

        model.save(save_path) # save final model
        clear_state(job_id)                  # clear resume state AFTER success

        save_training_log(final_name, history,model_type=model_type)
        
        gpus = tf.config.list_physical_devices("GPU")
        if gpus:
            device_name = tf.config.experimental.get_device_details(gpus[0]).get("device_name", "GPU")
            hardware_used = f"GPU ({device_name})"
        else:
            hardware_used = f"CPU ({platform.processor()})"



        metadata = {
            "architecture": (
                "yolo" if model_type =="yolo"
                else "mobilenetv2_pretrained" if USE_MOBILENET
                else "custom_cnn_from_scratch"
                ),
            "img_size": [224, 224],
            "filename": final_name,
            "num_classes": train_gen.num_classes,
            "batch_size_used": batch_size,
            "epochs_used": epochs,
            "data_size": num_images,
            "model_complexity": model_complexity,
            "mixed_precision": USE_MIXED_PRECISION,
            "label_smoothing": 0.05,
            "model_version": 2,
            "model_type":model_type,
            "temperature": 1.0,
            "job_id": job_id,
            "user_model_name": model_name,
            "hardware": hardware_used,

        }
        
        with _lock:
            p = TRAIN_PROGRESS.get(job_id, {})
            start_time = p.get("start_time")

        if start_time:
            elapsed_seconds = int(time.time() - start_time)
            from app.ml.train_progress import format_training_time
            training_time = format_training_time(elapsed_seconds)
        else:
            training_time = "0 mins"


        metadata["training_time"] = training_time
        metadata["total_training_seconds"] = elapsed_seconds
        
        with open(save_path.replace(".h5", "_meta.json"), "w") as f:
            json.dump(metadata, f)

        class_names = [k for k, _ in sorted(train_gen.class_indices.items(), key=lambda x: x[1])]
        with open(save_path.replace(".h5", "_classes.json"), "w") as f:
            json.dump({"classes": class_names}, f)

        return final_name, save_path

    finally:
        shutil.rmtree(temp_extract, ignore_errors=True)
