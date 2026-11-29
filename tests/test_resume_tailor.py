from src.resume_tailor import render_tailored_markdown


def test_tailored_resume_does_not_add_job_facts():
    base = "# Jane Doe\n## Skills\n- Python\n"
    output = render_tailored_markdown(base, {"role": "Backend Engineer", "company": "Example Corp"})
    assert "Jane Doe" in output
    assert "Python" in output
    assert "Example Corp" in output
    assert "No experience, skill, company, or metric was invented" in output
