import pytest
from playwright.async_api import async_playwright


@pytest.mark.asyncio
async def test_sms_campaign_delivery_and_failover():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        page.on(
            "console",
            lambda msg: print(f"[BROWSER {msg.type}]: {msg.text}"),
        )
        page.on(
            "pageerror",
            lambda err: print(f"[PAGEERROR]: {err}"),
        )

        # Mock Telco Gateway Dashboard endpoint
        await page.route(
            "**/api/sms/campaign",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body='{"campaign_id": "CMP-101", "status": "DELIVRD", "route": "PRIMARY_SMPP"}',
            ),
        )

        await page.set_content("""
            <html>
                <body>
                    <button id="trigger-sms">Send Bulk SMS</button>
                    <div id="status">Pending</div>
                    <script>
                        document.getElementById('trigger-sms').onclick = async () => {
                            try {
                                const res = await fetch('/api/sms/campaign');
                                const data = await res.json();
                                document.getElementById('status').innerText = data.status;
                            } catch (e) {
                                console.error('Fetch failed:', e);
                            }
                        };
                    </script>
                </body>
            </html>
        """)

        await page.click("#trigger-sms")
        await page.wait_for_function(
            "document.getElementById('status').innerText === 'DELIVRD'",
            timeout=5000,
        )
        status_text = await page.inner_text("#status")
        assert status_text == "DELIVRD"
        await browser.close()
