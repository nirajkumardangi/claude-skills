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
    "vivek": dict(hair_style="parted_male", hair="#181518", outfit="#3B334D", outfit_accent="#D8C8A8",
                  lower_outfit="#1C1B24", outfit_style="collared_shirt", beard_style="goatee",
                  mustache_style="thin", glasses_style="none"),
    "maa": dict(outfit="#7B2D36", outfit_accent="#D4A44C", lower_outfit="#5E1E26",
                outfit_style="saree", hair_style="hooded_saree", glasses_style="round", bindi_color="#6E1420"),
    "guddu": dict(skin="#B88262", glasses_style="none", outfit="#7A2E2E", outfit_accent="#E2C17A",
                  lower_outfit="#22252B", outfit_style="jacket"),
    "balwinder": dict(hair_style="turban", outfit="#4A5D3F", outfit_accent="#8C362B",
                      lower_outfit="#23262B", outfit_style="jacket", beard_style="full_beard",
                      mustache_style="handlebar", glasses_style="none", body_build="broad"),
}


def build_cast(story_seed="khula-darwaza"):
    raw = he.generate_unique_cast(story_seed, ROLES)
    cast = {}
    for name, dna in raw.items():
        d = dict(dna)
        d.update(WARDROBE.get(name, {}))
        cast[name] = d
    return cast
