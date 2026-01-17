# Analyze confidence quality

import numpy as np

def analyze_confidence(confidences):
    confidences = np.array(confidences)

    return {
        "mean_confidence": float(confidences.mean()),
        "low_confidence_ratio": float((confidences < 0.5).mean()),
        "high_confidence_ratio": float((confidences > 0.9).mean())
    }
