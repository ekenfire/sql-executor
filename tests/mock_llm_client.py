from llm_client import LLMClient


class MockLLMClient(LLMClient):
    def __init__(self, api_key: str = None):
        self.api_key = api_key
        self.sql_response = "SELECT * FROM users"

    async def generate(self, prompt: str, system_prompt: str = None) -> str:
        if "所有用户" in prompt or "users" in prompt.lower():
            return "SELECT * FROM users"
        elif "订单" in prompt or "orders" in prompt.lower():
            return "SELECT * FROM orders"
        elif "产品" in prompt or "products" in prompt.lower():
            return "SELECT * FROM products"
        else:
            return "self.sql_response"
