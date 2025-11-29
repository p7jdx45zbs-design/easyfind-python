# image_compare: lightweight comparator using perceptual hashing (imagehash).
# Replace or extend with CLIP embeddings later when GPU/torch available.

from PIL import Image
import imagehash
import os
from typing import List, Tuple

def compute_phash(image_path: str) -> str:
    img = Image.open(image_path).convert("RGB")
    ph = imagehash.phash(img)
    return ph.__str__()  # hex string

def hamming_distance_hex(hex1: str, hex2: str) -> int:
    # convert hex string to int then xor
    h1 = int(hex1, 16)
    h2 = int(hex2, 16)
    x = h1 ^ h2
    return x.bit_count()

def compare_query_to_index(query_phash: str, index: List[Tuple[int, str, str]]) -> List[Tuple[int, str, int]]:
    """
    index: list of tuples (image_id, filename, phash)
    returns sorted list of (image_id, filename, distance) ascending by distance
    """
    results = []
    for img_id, fname, ph in index:
        if ph is None:
            continue
        dist = hamming_distance_hex(query_phash, ph)
        results.append((img_id, fname, dist))
    results.sort(key=lambda x: x[2])
    return results
