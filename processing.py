CAPACITY = 500
THRESHOLD = 20


def analyse(buffer, capacity=CAPACITY, threshold=THRESHOLD):
    mean = sum(buffer) / len(buffer)
    percent = min(100, max(0, mean * 100 / capacity))
    return mean, percent, percent < threshold
