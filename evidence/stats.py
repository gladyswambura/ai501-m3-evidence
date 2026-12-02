"""What can we honestly say about a set of delivery times?"""
import random
import statistics

MINIMUM = 30  # below this we do not give a conclusion


def trimmed_mean(values, cut=0.05):
    """Average after removing the smallest and largest 5 percent."""
    ordered = sorted(values)
    k = int(len(ordered) * cut)
    return statistics.fmean(ordered[k:len(ordered) - k])


def interval(values, repeats=1000, seed=1):
    """Bootstrap 95% interval for the average: resample many times."""
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choices(values, k=len(values)))
                   for _ in range(repeats))
    return means[int(repeats * 0.025)], means[int(repeats * 0.975) - 1]


def summarise(values):
    if len(values) < MINIMUM:
        return {"count": len(values), "conclusion": "not enough evidence"}
    low, high = interval(values)
    return {"count": len(values), "mean": statistics.fmean(values),
            "median": statistics.median(values), "trimmed_mean": trimmed_mean(values),
            "low": low, "high": high, "largest": max(values),
            "conclusion": "describes these records only"}