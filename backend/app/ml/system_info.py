import tensorflow as tf

def get_system_info():
    gpus = tf.config.list_physical_devices("GPU")
    if not gpus:
        return {"device": "CPU"}

    details = tf.config.experimental.get_device_details(gpus[0])
    mem = details.get("memory_limit", 0) / (1024 ** 2)

    return {
        "device": "GPU",
        "gpu_memory_mb": int(mem)
    }
