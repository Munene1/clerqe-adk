from clerqe_adk import Agent


def create_support_agent(**options):
    agent = Agent("Support Agent", "Help customers check orders and refund eligibility.", **options)

    @agent.tool
    def get_order(order_id: str) -> dict[str, str]:
        """Look up an order by its ID and return its current status."""
        return {"order_id": order_id, "status": "delivered"}

    @agent.tool
    async def check_refund(order_id: str) -> dict[str, object]:
        """Check whether the order is eligible for a refund."""
        return {"order_id": order_id, "eligible": True}

    return agent


if __name__ == "__main__":
    agent = create_support_agent()
    try:
        for text in agent.stream("Where is order ORD-123 and can I get a refund?"):
            print(text, end="", flush=True)
        print()
    finally:
        agent.close()
