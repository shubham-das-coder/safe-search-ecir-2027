def variants(history, similarities, threshold):
    noise = "Where do penguins live?"
    for n in [1, 2, 3, 5, 10]:
        h = history[-n:]
        yield str(n), h, [noise]*n, min(similarities[-n:]) >= threshold
    # Same multiset of questions at every displacement.
    recent = history[-4:]
    for position in range(5):
        yield f"distance_{4-position}", recent, recent[:position]+[noise]+recent[position:], False

