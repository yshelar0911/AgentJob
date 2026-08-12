from __future__ import annotations

import re
from typing import Any


# ---------------------------------------------------------------------------
# Salary patterns
# ---------------------------------------------------------------------------

LPA_RANGE_RE = re.compile(
    r"(?P<low>\d+(?:\.\d+)?)\s*(?:-|to)\s*"
    r"(?P<high>\d+(?:\.\d+)?)\s*"
    r"(?:lpa|lakhs?\s*(?:per\s*annum|pa)?)\b",
    re.IGNORECASE,
)

LPA_SINGLE_RE = re.compile(
    r"(?P<value>\d+(?:\.\d+)?)\s*"
    r"(?:lpa|lakhs?\s*(?:per\s*annum|pa)?)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Experience patterns
# ---------------------------------------------------------------------------

EXPERIENCE_RANGE_RE = re.compile(
    r"(?P<low>\d+(?:\.\d+)?)\s*(?:-|to)\s*"
    r"(?P<high>\d+(?:\.\d+)?)\s*(?:years?|yrs?)",
    re.IGNORECASE,
)

EXPERIENCE_SINGLE_RE = re.compile(
    r"(?P<value>\d+(?:\.\d+)?)\s*(?:years?|yrs?)",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Role seniority keywords
# ---------------------------------------------------------------------------

SENIORITY_KEYWORDS = {
    "lead",
    "senior",
    "sr",
    "principal",
    "architect",
    "staff",
    "manager",
    "director",
    "head",
}

# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------


def _normalize(value: Any) -> str:
    """
    Convert a value into normalized lowercase text.
    """
    return re.sub(r"\s+", " ", str(value or "")).strip().lower()


def _contains(text: str, phrase: str) -> bool:
    """
    Case-insensitive whole-word/phrase matching.

    Prevents false matches such as:
        'java' matching 'javascript'
    """
    phrase = _normalize(phrase)

    if not phrase:
        return False

    pattern = (
        r"(?<![a-z0-9])"
        + re.escape(phrase)
        + r"(?![a-z0-9])"
    )

    return re.search(pattern, text) is not None


# ---------------------------------------------------------------------------
# Salary extraction
# ---------------------------------------------------------------------------


def extract_max_salary_lpa(text: str) -> float | None:
    """
    Extract the highest salary value mentioned in LPA.

    Examples:
        '8-12 LPA'      -> 12
        '8 to 12 LPA'   -> 12
        '10 LPA'        -> 10
        'Salary: 10 LPA' -> 10
    """
    normalized = _normalize(text)

    values: list[float] = []

    ranges = list(LPA_RANGE_RE.finditer(normalized))

    for match in ranges:
        values.append(float(match.group("high")))

    covered_ranges = [
        (match.start(), match.end())
        for match in ranges
    ]

    for match in LPA_SINGLE_RE.finditer(normalized):
        if not any(
            start <= match.start() < end
            for start, end in covered_ranges
        ):
            values.append(float(match.group("value")))

    return max(values) if values else None


# ---------------------------------------------------------------------------
# Experience extraction
# ---------------------------------------------------------------------------


def extract_experience_range(
    text: str,
) -> tuple[float, float] | None:
    """
    Extract an experience range.

    Examples:
        '3-5 years'    -> (3, 5)
        '5 to 8 years' -> (5, 8)
    """
    normalized = _normalize(text)

    matches = list(EXPERIENCE_RANGE_RE.finditer(normalized))

    if matches:
        match = matches[0]

        return (
            float(match.group("low")),
            float(match.group("high")),
        )

    single = EXPERIENCE_SINGLE_RE.search(normalized)

    if single:
        value = float(single.group("value"))
        return value, value

    return None


# ---------------------------------------------------------------------------
# Experience scoring
# ---------------------------------------------------------------------------


def _experience_score(
    job_text: str,
    candidate_experience: float,
) -> float:
    """
    Score how well the job's experience requirement matches
    the candidate's experience.

    Returns:
        10 points = excellent match
         5 points = acceptable match
         0 points = poor/unknown match

    The function deliberately does not completely reject jobs
    when experience is not disclosed.
    """

    experience_range = extract_experience_range(job_text)

    # Job does not disclose experience.
    if experience_range is None:
        return 5.0

    minimum, maximum = experience_range

    # Candidate is inside the advertised range.
    if minimum <= candidate_experience <= maximum:
        return 10.0

    # Candidate is slightly below the minimum.
    #
    # Example:
    # Candidate = 3.7
    # Job = 4-6 years
    #
    # This is still potentially worth applying.
    if candidate_experience < minimum:
        gap = minimum - candidate_experience

        if gap <= 1.0:
            return 7.0

        if gap <= 2.0:
            return 4.0

        return 0.0

    # Candidate has more experience than required.
    #
    # This is generally less problematic than being
    # substantially under-qualified.
    if candidate_experience > maximum:
        gap = candidate_experience - maximum

        if gap <= 1.5:
            return 8.0

        if gap <= 3.0:
            return 5.0

        return 2.0

    return 0.0


# ---------------------------------------------------------------------------
# Seniority scoring
# ---------------------------------------------------------------------------


def _seniority_score(
    title: str,
    job_text: str,
    candidate_experience: float,
) -> float:
    """
    Penalize clearly senior/lead positions when the
    candidate has significantly less experience.

    Returns:
        0.0  = no penalty
       -5.0  = moderate penalty
      -10.0  = strong penalty
    """

    normalized_title = _normalize(title)

    seniority_found = any(
        _contains(normalized_title, keyword)
        for keyword in SENIORITY_KEYWORDS
    )

    if not seniority_found:
        return 0.0

    experience_range = extract_experience_range(job_text)

    if experience_range is None:
        # Senior/Lead title but no experience information.
        # Apply a small penalty rather than rejecting.
        return -3.0

    minimum, maximum = experience_range

    # Candidate is already within the advertised range.
    if minimum <= candidate_experience <= maximum:
        return 0.0

    # Candidate is substantially below the requirement.
    if candidate_experience < minimum:
        gap = minimum - candidate_experience

        if gap >= 4:
            return -10.0

        if gap >= 2:
            return -7.0

        return -3.0

    # Candidate is above the advertised range.
    if candidate_experience > maximum:
        gap = candidate_experience - maximum

        if gap >= 5:
            return -5.0

        return 0.0

    return 0.0


# ---------------------------------------------------------------------------
# Location scoring
# ---------------------------------------------------------------------------


def _location_score(
    job_text: str,
    locations: list[str],
) -> float:
    """
    Location scoring based on user's preferred order.

    Current preference order from profile.yaml:

        1. Pune
        2. Mumbai
        3. Bangalore
        4. Hyderabad

    Returns:
        Pune       -> 15
        Mumbai     -> 12
        Bangalore  -> 10
        Hyderabad  -> 8
        Other      -> 0
    """

    location_weights = {
        "pune": 15.0,
        "mumbai": 12.0,
        "bangalore": 10.0,
        "hyderabad": 8.0,
    }

    best_score = 0.0

    for location in locations:
        normalized_location = _normalize(location)

        for preferred_location, weight in location_weights.items():
            if _contains(normalized_location, preferred_location):
                if _contains(job_text, preferred_location):
                    best_score = max(best_score, weight)

    return best_score


# ---------------------------------------------------------------------------
# Work mode scoring
# ---------------------------------------------------------------------------


def _work_mode_score(
    job_text: str,
    work_modes: list[str],
) -> float:
    """
    Award points when the job matches a preferred work mode.
    """

    mode_weights = {
        "remote": 5.0,
        "hybrid": 5.0,
        "wfo": 5.0,
        "work from office": 5.0,
        "work from home": 5.0,
    }

    best_score = 0.0

    for mode in work_modes:
        normalized_mode = _normalize(mode)

        for known_mode, weight in mode_weights.items():
            if _contains(normalized_mode, known_mode):
                if _contains(job_text, known_mode):
                    best_score = max(best_score, weight)

    return best_score


# ---------------------------------------------------------------------------
# Main matcher
# ---------------------------------------------------------------------------


def score_job(
    job: dict[str, Any],
    profile: dict[str, Any],
) -> float:
    """
    Calculate the overall job match score.

    Maximum base score:

        Role        = 35
        Skills      = 35
        Location    = 15
        Work mode   = 5
        Salary      = 10
        Experience  = 10

    Seniority penalties may then reduce the score.

    Final score is always between 0 and 100.
    """

    preferences = profile["preferences"]
    candidate = profile["candidate"]

    title = str(job.get("title", ""))
    description = str(job.get("description", ""))
    location = str(job.get("location", ""))
    company = str(job.get("company", ""))

    # Include title separately because seniority and role matching
    # depend heavily on the job title.
    job_text = _normalize(
        " ".join(
            [
                title,
                description,
                location,
                company,
            ]
        )
    )

    # ------------------------------------------------------------------
    # 1. Exclusion keywords
    # ------------------------------------------------------------------

    exclude_keywords = [
        keyword
        for keyword in preferences.get("exclude_keywords", [])
        if str(keyword).strip()
    ]

    if any(
        _contains(job_text, keyword)
        for keyword in exclude_keywords
    ):
        return 0.0

    # ------------------------------------------------------------------
    # 2. Preferences
    # ------------------------------------------------------------------

    roles = [
        role
        for role in preferences.get("roles", [])
        if str(role).strip()
    ]

    skills = [
        skill
        for skill in preferences.get("skills", [])
        if str(skill).strip()
    ]

    locations = [
        location_item
        for location_item in preferences.get("locations", [])
        if str(location_item).strip()
    ]

    work_modes = [
        mode
        for mode in preferences.get("work_modes", [])
        if str(mode).strip()
    ]

    # ------------------------------------------------------------------
    # 3. Role matching
    # ------------------------------------------------------------------

    role_hits = sum(
        _contains(job_text, role)
        for role in roles
    )

    role_score = (
        min(
            role_hits / max(1, min(2, len(roles))),
            1.0,
        )
        * 35.0
    )

    # ------------------------------------------------------------------
    # 4. Skill matching
    # ------------------------------------------------------------------

    skill_hits = sum(
        _contains(job_text, skill)
        for skill in skills
    )

    skill_score = (
        min(
            skill_hits / max(1, min(6, len(skills))),
            1.0,
        )
        * 35.0
    )

    # ------------------------------------------------------------------
    # 5. Location matching
    # ------------------------------------------------------------------

    location_score = _location_score(
        job_text,
        locations,
    )

    # ------------------------------------------------------------------
    # 6. Work-mode matching
    # ------------------------------------------------------------------

    work_mode_score = _work_mode_score(
        job_text,
        work_modes,
    )

    # ------------------------------------------------------------------
    # 7. Salary matching
    # ------------------------------------------------------------------

    minimum_salary = float(
        preferences.get("minimum_salary_lpa", 0)
    )

    max_salary = extract_max_salary_lpa(job_text)

    salary_score = 0.0

    if (
        max_salary is not None
        and max_salary >= minimum_salary
    ):
        salary_score = 10.0

    # ------------------------------------------------------------------
    # 8. Experience matching
    # ------------------------------------------------------------------

    candidate_experience = float(
        candidate.get("experience_years", 0)
    )

    experience_score = _experience_score(
        job_text,
        candidate_experience,
    )

    # ------------------------------------------------------------------
    # 9. Seniority penalty
    # ------------------------------------------------------------------

    seniority_penalty = _seniority_score(
        title,
        job_text,
        candidate_experience,
    )

    # ------------------------------------------------------------------
    # 10. Final score
    # ------------------------------------------------------------------

    score = (
        role_score
        + skill_score
        + location_score
        + work_mode_score
        + salary_score
        + experience_score
        + seniority_penalty
    )

    return round(
        max(0.0, min(score, 100.0)),
        1,
    )