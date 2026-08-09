"""SuperJob "web" client - reverse-engineered, cookie-authenticated access.

Mirrors ``hh_web``: the point is to let a job-seeker search SuperJob with just a
pasted browser session (cookies), from the applicant's perspective - NOT the
employer-facing official ``api.superjob.ru`` (which needs a Secret Key and only
exposes an employer view). See ``docs/research/superjob_web_api.md``.
"""
