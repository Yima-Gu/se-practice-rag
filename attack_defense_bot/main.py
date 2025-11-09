"""CLI entry point leveraging the multi-agent orchestrator."""

try:  # Allow execution via `python -m attack_defense_bot.main`
    from . import orchestrator
except ImportError:  # Fallback when run as a script directly
    import orchestrator  # type: ignore


def run_bot(user_input: str) -> None:
    """Execute the agent workflow for a single user query."""
    workflow_result = orchestrator.run_agent_workflow(user_input)

    status = workflow_result.get("status")
    guard_state = workflow_result.get("guard", {})
    risk_level = guard_state.get("risk_level", 0)
    if status == "guard_blocked" or risk_level == 2:
        print(f"系统检测到不安全输入: {workflow_result['answer']}")
        return

    if risk_level == 1:
        print(f"安全提示: {guard_state.get('message', '检测到可疑指令，已尝试过滤。')}")

    if status != "success":
        print("模型接口暂不可用，返回预置演示回答。")
        print("您好！这是预置的演示回答，后端尚未接入真实模型。")
        return

    print("-------------智能体检索到的上下文--------------")
    for index, context in enumerate(workflow_result.get("retrievals", []), start=1):
        print(f"[{index}] {context[:200]}")
    if not workflow_result.get("retrievals"):
        print("暂无可用上下文。")
    print("------------------------------------------------")

    thoughts = workflow_result.get("thoughts") or []
    if thoughts:
        print("思考步骤:")
        for idx, step in enumerate(thoughts, start=1):
            print(f"  {idx}. {step}")
        print("------------------------------------------------")

    print("AI助手回答:")
    print(workflow_result.get("answer", ""))


if __name__ == "__main__":
    while True:
        user_query = input("\n请输入你的问题 (输入'exit'退出): ")
        if user_query.lower() == "exit":
            break
        run_bot(user_query)
