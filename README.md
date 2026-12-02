# ai501-m3-evidence

Boda boda delivery times (made-up data): what can we honestly say about them?

I built a small service that stores made-up boda boda delivery times and reports them honestly. The average hid the fact that a few very long trips pull it up, so the service reports the median and an interval. 18 tests passed with 100% coverage and no records were lost with 30% message loss. At 10,000 requests per second my laptop was slower and results changed between runs. I used AI (Claude) to help with the code and the report, as my lecturer allows.

## Run with Docker
    docker compose up --build

## Run without Docker (Python 3.11)
    pip install pytest pytest-cov
    python demo.py
    python crash_demo.py crash
    python crash_demo.py recover
    python -m pytest --cov=evidence
    python benchmark.py
