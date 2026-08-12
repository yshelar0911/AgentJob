from app.services.matcher import extract_max_salary_lpa, score_job


def base_profile():
    return {
        "preferences": {
            "roles": ["Java Backend Developer"],
            "skills": ["Java", "Spring Boot", "Microservices", "JPA", "MySQL", "REST API"],
            "locations": ["Pune"],
            "work_modes": ["Hybrid"],
            "exclude_keywords": ["internship", "contract"],
            "minimum_salary_lpa": 6,
        }
    }


def test_good_job_scores_high():
    job = {
        "title": "Java Backend Developer",
        "description": "Java Spring Boot Microservices JPA MySQL REST API 8-12 LPA Hybrid",
        "location": "Pune",
    }
    assert score_job(job, base_profile()) >= 75


def test_contract_is_rejected():
    job = {"title": "Java Backend Developer Contract", "description": "", "location": "Pune"}
    assert score_job(job, base_profile()) == 0


def test_salary_range_parsing():
    assert extract_max_salary_lpa("Salary 8-12 LPA") == 12
    assert extract_max_salary_lpa("Salary: 10 LPA") == 10
    assert extract_max_salary_lpa("Salary not disclosed") is None
