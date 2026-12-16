"""Split text into chunks."""


def split_into_chunks(text, size=150, overlap=30):
    """Split text into chunks of `size` words that share `overlap` words."""
    if not 0 <= overlap < size:
        raise ValueError("The overlap must be smaller than the chunk size.")

    words = text.split()
    step = size - overlap
    end = max(len(words) - overlap, 1)  # avoids a last chunk made only of overlap
    return [" ".join(words[i:i + size]) for i in range(0, end, step)]
