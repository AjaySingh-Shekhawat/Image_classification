import numpy as np

def apply_temperature(logits, T=2.0):
    exp = np.exp(logits / T)
    return exp / np.sum(exp)
