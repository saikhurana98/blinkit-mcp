from .base import BaseService


class OrderTrackingService(BaseService):
    ORDERS_URL = "https://blinkit.com/orders"

    async def check_order_status(self) -> str:
        """Navigate to the orders page and return current order status."""
        try:
            await self.page.goto(self.ORDERS_URL, wait_until="domcontentloaded", timeout=20000)
            await self.page.wait_for_timeout(3000)

            # Detect login wall
            if await self.page.is_visible("text=Login", timeout=3000):
                return "Not logged in. Please login first using the login tool."

            # Wait for orders to render
            await self.page.wait_for_timeout(2000)

            output_lines = []

            # --- Active / live order banner (shown on homepage too) ---
            live_banner = self.page.locator(
                "[class*='ActiveOrder'], [class*='active-order'], [class*='LiveOrder'], [class*='live-order']"
            )
            if await live_banner.count() > 0:
                banner_text = await live_banner.first.inner_text()
                output_lines.append("LIVE ORDER:\n" + banner_text.strip())

            # --- Orders list ---
            # Blinkit renders orders as cards; try multiple selector patterns
            order_cards = self.page.locator(
                "[class*='OrderCard'], [class*='order-card'], [class*='OrderItem'], [class*='order-item']"
            )

            count = await order_cards.count()

            if count == 0:
                # Fallback: grab anything with order-related text structure
                order_cards = self.page.locator("section, article, [data-testid*='order']")
                count = await order_cards.count()

            if count == 0:
                # Last resort: dump visible page text for the AI to interpret
                body_text = await self.page.inner_text("body")
                # Trim to relevant section
                idx = body_text.lower().find("order")
                if idx != -1:
                    snippet = body_text[max(0, idx - 100): idx + 2000]
                    return f"Orders page loaded. Relevant content:\n{snippet.strip()}"
                return "Orders page loaded but no orders found. You may have no past orders."

            # Extract up to 3 most recent orders
            for i in range(min(count, 3)):
                card = order_cards.nth(i)
                try:
                    text = await card.inner_text()
                    if text.strip():
                        label = "CURRENT ORDER" if i == 0 else f"ORDER {i + 1}"
                        output_lines.append(f"{label}:\n{text.strip()}")
                except Exception:
                    continue

            if output_lines:
                return "\n\n---\n\n".join(output_lines)

            return "Orders page loaded but could not extract order details."

        except Exception as e:
            return f"Error checking order status: {e}"
