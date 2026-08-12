from app.config import load_profile
from app.services.matcher import _contains


def normalize(value):
    import re
    return re.sub(r"\s+", " ", str(value or "")).strip().lower()


def main():
    profile = load_profile()

    job = {
        "title": "Java Back End Developer",
        "company": "Capgemini",
        "location": "Hybrid - Pune, Hyderabad, Chennai",
        "description": (
            "Mandatory Skills: Strong proficiency in Java and "
            "Spring Boot and microservices"
        ),
    }

    text = normalize(
        " ".join(
            [
                job["title"],
                job["description"],
                job["location"],
                job["company"],
            ]
        )
    )

    print("=" * 80)
    print("NORMALIZED JOB TEXT")
    print("=" * 80)
    print(text)

    print("\n" + "=" * 80)
    print("ROLE MATCHES")
    print("=" * 80)

    for role in profile["preferences"]["roles"]:
        if _contains(text, role):
            print(f"YES : {role}")
        else:
            print(f"NO  : {role}")

    print("\n" + "=" * 80)
    print("SKILL MATCHES")
    print("=" * 80)

    for skill in profile["preferences"]["skills"]:
        if _contains(text, skill):
            print(f"YES : {skill}")
        else:
            print(f"NO  : {skill}")

    print("\n" + "=" * 80)
    print("LOCATION MATCHES")
    print("=" * 80)

    for location in profile["preferences"]["locations"]:
        if _contains(text, location):
            print(f"YES : {location}")
        else:
            print(f"NO  : {location}")

    print("\n" + "=" * 80)
    print("WORK MODE MATCHES")
    print("=" * 80)

    for mode in profile["preferences"]["work_modes"]:
        if _contains(text, mode):
            print(f"YES : {mode}")
        else:
            print(f"NO  : {mode}")


if __name__ == "__main__":
    main()