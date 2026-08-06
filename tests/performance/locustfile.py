from locust import HttpUser, task, between


class DashboardUser(HttpUser):
    """
    Simulates a Medici dashboard user polling portfolio, market, and trading signals.
    Run against a live or test server with:
        locust -f tests/performance/locustfile.py --headless -u 10 -r 2 --run-time 30s --host=http://localhost:8000
    """

    wait_time = between(1, 3)
    host = "http://localhost:8000"

    @task(4)
    def get_portfolio(self):
        with self.client.get("/api/portfolio", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Portfolio failed with status {response.status_code}")

    @task(4)
    def get_market(self):
        with self.client.get("/api/market", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Market failed with status {response.status_code}")

    @task(3)
    def get_signals(self):
        with self.client.get("/api/signals", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Signals failed with status {response.status_code}")

    @task(2)
    def get_performance(self):
        with self.client.get(
            "/api/performance?days=30", catch_response=True
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(
                    f"Performance failed with status {response.status_code}"
                )

    @task(1)
    def get_sync_status(self):
        with self.client.get("/api/sync/status", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(
                    f"Sync status failed with status {response.status_code}"
                )
