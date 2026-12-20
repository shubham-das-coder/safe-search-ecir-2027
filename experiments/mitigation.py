def select(history, similarities, threshold):
    # Only past question text and question-question cosine enter this function.
    yield "recent", history[-2:]
    yield "semantic", [h for h, s in zip(history, similarities) if s >= threshold]
    start = max((i+1 for i,s in enumerate(similarities) if s < threshold), default=0)
    yield "transition", history[start:]
    weights = [s * 0.85**i for i,s in enumerate(reversed(similarities))][::-1]
    indices = sorted(range(len(history)), key=weights.__getitem__, reverse=True)[:3]
    yield "weighted", [history[i] for i in sorted(indices)]
