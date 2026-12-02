"""Unique Character DNA for KHULA DARWAZA (generated fresh for this story, never cloned)."""
import horror_engine as he

ROLES = [
    {"name": "aman", "gender": "male", "age": "adult"},
    {"name": "megha", "gender": "female", "age": "adult"},
    {"name": "saleem", "gender": "male", "age": "adult"},
    {"name": "ramu", "gender": "male", "age": "elder"},
    {"name": "vivek", "gender": "male", "age": "adult"},
    {"name": "maa", "gender": "female", "age": "elder"},
    {"name": "guddu", "gender": "male", "age": "adult"},
    {"name": "balwinder", "gender": "male", "age": "elder"},
]

# Story-specific wardrobe only (faces, builds, hair, skin stay exactly as generated).
WARDROBE = {
    "aman": dict(glasses_style="none", beard_style="stubble", mustache_style="none",
                 outfit="#1F5F7A", outfit_accent="#F2A541", lower_outfit="#1B2328", outfit_style="jacket"),
    "megha": dict(hair_style="long_loose", outfit="#EDEAE2", outfit_accent="#CFC8B8",
                  lower_outfit="#E4E0D6", outfit_style="salwar_dupatta", bindi_color=None),
    "ramu": dict(outfit="#8A7A4E", outfit_accent="#3A3A3A", lower_outfit="#6E6240"),
    "guddu": dict(skin="#B88262", glasses_style="none", outfit="#7A2E2E", outfit_accent="#E2C17A",
                  lower_outfit="#22252B", outfit_style="jacket"),
}


def build_cast(story_seed="khula-darwaza"):
    raw = he.generate_unique_cast(story_seed, ROLES)
    cast = {}
    for name, dna in raw.items():
        d = dict(dna)
        d.update(WARDROBE.get(name, {}))
        cast[name] = d
    return cast
