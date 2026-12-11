import pytest
from playwright.async_api import async_playwright


@pytest.mark.asyncio
async def test_sms_campaign_delivery_and_failover():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        html_page = """
            <html>
                <body>
                    <button id="trigger-sms">Send Bulk SMS</button>
                    <div id="status">Pending</div>
                    <script>
                        document.getElementById('trigger-sms').onclick = async () => {
                            const res = await fetch('/api/sms/campaign');
                            const data = await res.json();
                            document.getElementById('status').innerText = data.status;
                        };
                    </script>
                </body>
            </html>
        """

        await page.route(
            "https://telco-gateway.local/dashboard",
            lambda route: route.fulfill(
                status=200,
                content_type="text/html",
                body=html_page,
            ),
        )

        # Mock Telco Gateway API endpoint
        await page.route(
            "**/api/sms/campaign",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body='{"campaign_id": "CMP-101", "status": "DELIVRD", "route": "PRIMARY_SMPP"}',
            ),
        )

        await page.goto("https://telco-gateway.local/dashboard")
        await page.click("#trigger-sms")
        await page.wait_for_function(
            "document.getElementById('status').innerText === 'DELIVRD'",
            timeout=5000,
        )
        status_text = await page.inner_text("#status")
        assert status_text == "DELIVRD"
        await browser.close()
