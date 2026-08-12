from app.config import load_profile
from app.services.matcher import score_job


def main():
    profile = load_profile()

    jobs = [
        {
            "title": "Java Back End Developer",
            "company": "Capgemini",
            "location": "Hybrid - Pune, Hyderabad, Chennai",
            "description": (
                "Mandatory Skills: Strong proficiency in Java and "
                "Spring Boot and microservices"
            ),
        },
        {
            "title": "Java Backend Developer",
            "company": "Lorven Technologies",
            "location": "Pune",
            "description": (
                "Open Shift, Authentication / Spring Security, "
                "Java, Spring Boot, Microservices"
            ),
        },
        {
            "title": "Java Back End Developer",
            "company": "eLabs Infotech",
            "location": "Pune, Hyderabad",
            "description": (
                "The ideal candidate should have strong experience "
                "in Java, Spring Boot, and Microservices"
            ),
        },
    ]

    for index, job in enumerate(jobs, 1):
        score = score_job(job, profile)

        print("\n" + "=" * 80)
        print(f"JOB {index}")
        print("=" * 80)
        print(f"Title       : {job['title']}")
        print(f"Company     : {job['company']}")
        print(f"Location    : {job['location']}")
        print(f"Description : {job['description']}")
        print(f"SCORE       : {score}")


if __name__ == "__main__":
    main()