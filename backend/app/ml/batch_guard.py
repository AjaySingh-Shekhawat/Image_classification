import tensorflow as tf
import psutil

def get_safe_batch_size(requested_bs: int) -> int:
    """
    Determines safe batch size based on available hardware.
    SaaS-safe, OOM-safe.
    """

    # ---- CPU ONLY ----
    gpus = tf.config.list_physical_devices("GPU")
    if not gpus:
        # CPU cannot handle large batches efficiently
        return max(1, min(requested_bs, 32))

    # ---- GPU PRESENT ----
    try:
        details = tf.config.experimental.get_device_details(gpus[0])
        total_mem = details.get("memory_limit")

        # Some drivers return None
        if total_mem is None:
            raise ValueError("GPU memory not detected")

        total_mem_mb = total_mem / (1024 ** 2)

    except Exception:
        # Conservative fallback
        total_mem_mb = 8000

    # ---- MEMORY → BATCH MAP ----
    if total_mem_mb >= 24000:
        max_bs = 1024
    elif total_mem_mb >= 16000:
        max_bs = 512
    elif total_mem_mb >= 12000:
        max_bs = 384
    elif total_mem_mb >= 8000:
        max_bs = 256
    elif total_mem_mb >= 4000:
        max_bs = 128
    else:
        max_bs = 64

    return max(1, min(requested_bs, max_bs))
