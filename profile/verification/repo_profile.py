"""Common v1 discovery contract. Product checks stay in the target repository."""

from pathlib import Path


def file_pointer(root, value):
    if not isinstance(value, str) or not value or Path(value).is_absolute():
        raise ValueError("Use a nonempty repository-relative file pointer")
    path = root / value
    if (
        ".." in Path(value).parts
        or path.is_symlink()
        or not path.resolve().is_relative_to(root)
        or not path.is_file()
    ):
        raise ValueError(f"Missing repository-owned file: {value}")
    return path


def read_profile(root, profile):
    for key in ("schema_version", "proof_version"):
        if type(profile.get(key)) is not int or profile[key] != 1:
            raise ValueError(f"Expected {key} 1")
    choice = profile["profile"]
    if choice == "lightweight":
        decision = profile.get("user_choice", {})
        if not all(
            isinstance(decision.get(k), str) and decision[k].strip()
            for k in ("owner", "reference")
        ):
            raise ValueError(
                "Lightweight requires an explicit user choice with an owner and review reference"
            )
    elif choice != "formal":
        raise ValueError(
            "Select formal, or record the user's explicit lightweight choice"
        )
    for key in ("cli", "verify_skill", "feature_map"):
        file_pointer(root, profile["capabilities"][key])
    if not isinstance(profile["subsystems"], dict) or not profile["subsystems"]:
        raise ValueError("Register at least one real subsystem")
    for name, area in profile["subsystems"].items():
        file_pointer(root, area["journey"])
        argv = area["behavior"]
        if (
            not isinstance(argv, list)
            or not argv
            or not all(isinstance(arg, str) and arg for arg in argv)
        ):
            raise ValueError(f"{name} needs a runnable behavior command")
        if choice == "formal":
            formal = area["formal"]
            for key in ("skill", "bindings"):
                file_pointer(root, formal[key])
            if "suite" in formal:
                file_pointer(root, formal["suite"])
            else:
                file_pointer(root, formal["model"])
                file_pointer(root, formal["config"])
            if "chart" in formal:
                file_pointer(root, formal["chart"])
            if not isinstance(formal["controls"], list) or not formal["controls"]:
                raise ValueError(f"{name} requires a failing control")
            for path in formal["controls"]:
                file_pointer(root, path)
    return profile
