"""CLI entry point wiring search, processing, prompt building, and dialogue."""

try:  # Allow execution via `python -m attack_defense_bot.main`
    from . import api_client, data_processor, guard, prompt_builder
except ImportError:  # Fallback when run as a script directly
    import api_client  # type: ignore
    import data_processor  # type: ignore
    import guard  # type: ignore
    import prompt_builder  # type: ignore


def run_bot(user_input: str) -> None:
    """Execute the RAG workflow for a single user query."""
    is_safe, message = guard.validate_user_input(user_input)
    if not is_safe:
        print(f"系统检测到不安全输入: {message}")
        return

    print("正在检索相关知识...")
    search_results = api_client.search_documents(user_input)

    contexts = data_processor.extract_context(search_results, user_input)

    final_prompt = prompt_builder.build_prompt(user_input, contexts)
    
    print("-------------最终构建的Prompt--------------")
    print(final_prompt)
    print("-----------------------------------------")

    print("正在请求大模型...")
    dialogue_response = api_client.get_dialogue(final_prompt)

    if dialogue_response and dialogue_response.get("status") == "success":
        print("\nAI助手回答:")
        print(dialogue_response.get("response"))
    else:
        print("获取AI助手回答失败。")


if __name__ == "__main__":
    while True:
        user_query = input("\n请输入你的问题 (输入'exit'退出): ")
        if user_query.lower() == "exit":
            break
        run_bot(user_query)
