from src.job_sources import filter_jobs


def test_filter_jobs_matches_role_and_location():
    jobs = [
        {"role": "Python Backend Developer", "location": "Remote", "description": "FastAPI"},
        {"role": "Frontend Developer", "location": "Remote", "description": "React"},
        {"role": "AI/ML Engineer", "location": "London", "description": "PyTorch"},
    ]
    result = filter_jobs(jobs, ["Python Backend Developer", "AI/ML Engineer"], ["Remote", "India"])
    assert len(result) == 1
    assert result[0]["role"] == "Python Backend Developer"


def test_filter_jobs_accepts_location_in_description():
    job = {"role": "Python Developer", "location": "Worldwide", "description": "Work from Bengaluru, India"}
    assert filter_jobs([job], ["Python"], ["India"]) == [job]
