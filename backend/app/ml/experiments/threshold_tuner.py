#Automatically adjust unknown_threshold
#Based on validation data

import numpy as np

def tune_threshold(confidences):
    return float(np.percentile(confidences, 25))
