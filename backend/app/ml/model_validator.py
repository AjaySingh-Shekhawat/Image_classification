import os
from PIL import Image

MIN_IMAGES = 100
MIN_IMAGES_PER_CLASS = 20
ALLOWED_EXT = (".jpg", ".jpeg", ".png")

def validate_dataset(train_dir: str, batch_size: int) -> int:
    """
    Validates dataset for training safety and quality.
    Raises ValueError if invalid.
    """

    if not os.path.exists(train_dir):
        raise ValueError("Training directory does not exist.")

    class_dirs = [
        d for d in os.listdir(train_dir)
        if os.path.isdir(os.path.join(train_dir, d))
    ]

    if len(class_dirs) < 2:
        raise ValueError("At least 2 classes are required.")

    total_images = 0

    for cls in class_dirs:
        cls_path = os.path.join(train_dir, cls)

        images = [
            f for f in os.listdir(cls_path)
            if f.lower().endswith(ALLOWED_EXT)
        ]

        if len(images) < MIN_IMAGES_PER_CLASS:
            raise ValueError(
                f"Class '{cls}' has only {len(images)} images. "
                f"Minimum {MIN_IMAGES_PER_CLASS} required."
            )

        # ---- CORRUPTED IMAGE CHECK (FAST) ----
        for img_name in images[:5]:  # sample check
            try:
                img_path = os.path.join(cls_path, img_name)
                with Image.open(img_path) as img:
                    img.verify()
            except Exception:
                raise ValueError(
                    f"Corrupted image detected: {img_path}"
                )

        total_images += len(images)

    if total_images < MIN_IMAGES:
        raise ValueError(
            f"Dataset too small. Found {total_images}, minimum {MIN_IMAGES} required."
        )

    if batch_size > total_images:
        raise ValueError(
            f"Batch size ({batch_size}) cannot exceed total images ({total_images})."
        )

    return total_images

def validate_yolo_dataset(train_dir:str):
    
    image_files = []
    label_files = []
    
    for root, _ ,files in os.walk(train_dir):
        for f in files:
            if f.lower().endswith(".jpg",".jpeg",".png"):
                image_files.append(os.path.join(root,f))
            elif f.lower().endswith(".txt"):
                label_files.append(os.path.join(root,f))
                
    if len(image_files) == 0:
        raise ValueError("No images found in dataset. Please upload a dataset with images.")
    if len(label_files) == 0:
        raise ValueError(
            "YOLO requires annotated dataset (.txt files labels missing ).\n"
            "Please upload dataset with YOLO annotations."
        )
    
    missing_labels = []
    for img_path in image_files:
        label_path = os.path.splitext(img_path)[0]+".txt"
        if not os.path.exists(label_path):
            missing_labels.append(img_path)
    if missing_labels:
        raise ValueError(
            f"Missing label files for {len(missing_labels)} images.\n"
            f"Example missing label: {missing_labels[0]}"
        )
    return len(image_files)