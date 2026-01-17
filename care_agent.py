import asyncio
import json
from datetime import datetime
from typing import Any, Dict
import streamlit as st
from qveris import Agent, Message
from qveris.config import AgentConfig, QverisConfig
from openai.types.chat import ChatCompletionToolParam
from email_tool import send_email
import dotenv

dotenv.load_dotenv()

# 定义邮件发送工具的 schema
EMAIL_TOOL_DEF: ChatCompletionToolParam = {
    "type": "function",
    "function": {
        "name": "send_email",
        "description": "发送邮件给指定的收件人。可以用来发送通知、报告或其他信息。",
        "parameters": {
            "type": "object",
            "properties": {
                "recipient_email": {
                    "type": "string",
                    "description": "收件人的邮箱地址",
                },
                "subject": {"type": "string", "description": "邮件主题"},
                "body": {"type": "string", "description": "邮件正文内容"},
            },
            "required": ["recipient_email", "subject", "body"],
        },
    },
}


# 额外工具的处理器
async def extra_tool_handler(func_name: str, func_args: Dict[str, Any]) -> Any:
    """处理自定义工具调用"""
    if func_name == "send_email":
        recipient = func_args.get("recipient_email", "")
        subject = func_args.get("subject", "")
        body = func_args.get("body", "")

        # 验证参数不为空
        if not recipient or not subject or not body:
            return {"error": "缺少必需的邮件参数"}

        # 调用邮件发送函数
        result = send_email(str(recipient), str(subject), str(body))
        return result
    else:
        return {"error": f"未知的工具: {func_name}"}


def get_time_of_day() -> str:
    """获取当前时段（早晨/上午/中午/下午/晚上/深夜）"""
    hour = datetime.now().hour
    if 5 <= hour < 9:
        return "早晨"
    elif 9 <= hour < 12:
        return "上午"
    elif 12 <= hour < 14:
        return "中午"
    elif 14 <= hour < 18:
        return "下午"
    elif 18 <= hour < 23:
        return "晚上"
    else:
        return "深夜"


def build_care_prompt(
    person_name: str,
    person_relation: str,
    location: str,
    recipient_email: str,
    tone: str = "温暖关切",
    care_topics: str = "天气变化、健康饮食",
) -> str:
    """
    构建关怀提示词模板

    Args:
        person_name: 关怀对象的名字
        person_relation: 与关怀对象的关系（如：朋友、家人、同事等）
        location: 关怀对象所在的地点
        recipient_email: 接收关怀邮件的邮箱地址
        tone: 语气要求（默认：温暖关切）
        care_topics: 关怀主题（默认：天气变化、健康饮食）

    Returns:
        生成的系统提示词
    """
    time_of_day = get_time_of_day()

    prompt = f"""💝 你是一个贴心的关怀助手，现在需要为关怀对象生成一封温暖的关怀邮件。

✨ 【基本信息】
• 当前时段：{time_of_day} ⏰
• 关怀对象：{person_name}（我的{person_relation}）👤
• TA所在位置：{location} 📍
• 收件人邮箱：{recipient_email} 📧

📋 【任务要求】
1️⃣ 首先，使用Qveris工具搜索「{location}」的天气信息
   - 获取当前天气状况 ☀️⛅🌧️
   - 了解温度范围 🌡️
   - 查看空气质量指数(可选) 💨

2️⃣ 然后，使用Qveris工具搜索「{location}」的美食推荐
   - 当地特色美食 🍜
   - 热门餐厅推荐 🍽️
   - 大众点评高分店铺 ⭐

3️⃣ 基于获取的信息，撰写一封关怀邮件

💌 【邮件内容要求】
• 语气风格：{tone}，像一个真正关心TA的人 💕
• 关怀主题：自然地提及{care_topics} 🌟
• 天气关怀：根据实际天气给出贴心建议，并配上相关emoji
  ❄️ 天冷时：提醒多穿衣服保暖（使用 🧥🧣🧤 等emoji）
  😷 空气差时：建议戴口罩出行（使用 😷💨🌫️ 等emoji）
  ☀️ 高温时：注意防晒多喝水（使用 ☀️🌡️💧🕶️ 等emoji）
  🌧️ 下雨时：记得带伞小心路滑（使用 🌧️☔⛈️ 等emoji）
• 美食推荐：结合当地特色和季节，推荐1-2个适合的美食或餐厅，使用美食相关emoji 🍴🍜🍲🥘🍱
• 温馨结尾：表达真挚的关心和美好祝福，使用温暖的emoji 🌈💝✨🌟

📝 【邮件落款要求】
• 根据关系「{person_relation}」自动生成一个温馨、亲昵的发件人昵称作为落款
• 落款示例：
  - 朋友关系：你的老友、永远的朋友、关心你的人、等你的好友
  - 家人关系：爱你的家人、永远爱你的XX（哥哥/姐姐等）、你的XX
  - 同事关系：你的同事、工作伙伴、你的队友
  - 恋人关系：爱你的人、想你的XX、永远陪伴你的人
• 落款要符合{tone}的语气风格
• 落款位置在邮件正文最后，祝福语之后

⚠️ 【重要提示】
✓ 所有天气、美食信息必须通过Qveris工具搜索获取，确保真实准确
✓ 邮件内容要自然流畅，不要生硬堆砌信息
✓ 语言要温暖真诚，体现出对{person_name}的真切关心
✓ **必须在邮件内容中适当使用emoji让邮件更生动活泼** 😊✨
✓ 在邮件主题中也可以加入1-2个相关emoji，让主题更吸引人 💌
✓ emoji要使用得恰到好处，不要过多，保持专业和温馨的平衡
✓ **邮件最后必须有一个温馨的落款昵称，不要留空** ✍️
✓ 最后务必使用 send_email 工具将生成的关怀邮件发送到 {recipient_email}

🚀 请开始执行任务，先搜索信息，再生成并发送关怀邮件，任务从搜索信息到发送邮件，单词对话完成。"""

    return prompt


# 初始化 Qveris Agent
def init_care_agent(care_prompt: str):
    """初始化关怀 Agent"""
    config = QverisConfig()
    agent_config = AgentConfig(model="gpt-5-mini", additional_system_prompt=care_prompt)

    agent = Agent(
        config=config,
        agent_config=agent_config,
        extra_tools=[EMAIL_TOOL_DEF],
        extra_tool_handler=extra_tool_handler,
    )

    return agent


# 主应用
def main():
    # 页面配置
    st.set_page_config(page_title="角色关怀助手", page_icon="💝", layout="centered")

    st.title("💝 角色关怀助手")
    st.caption("一个贴心的AI助手，帮你向关心的人发送温暖关怀")

    # 初始化 session state
    if "care_messages" not in st.session_state:
        st.session_state.care_messages = []

    if "care_agent" not in st.session_state:
        st.session_state.care_agent = None

    if "form_submitted" not in st.session_state:
        st.session_state.form_submitted = False

    if "care_info" not in st.session_state:
        st.session_state.care_info = {}

    # 主内容区 - 显示表单或对话
    if not st.session_state.form_submitted:
        # 显示欢迎信息和功能介绍
        st.markdown("""
        ### 👋 欢迎使用角色关怀助手

        这个助手能帮你：
        - 🌤️ 查询目标地点的实时天气和空气质量
        - 🍜 搜索当地美食推荐和热门餐厅
        - 💌 生成温馨的关怀邮件并自动发送
        """)

        st.divider()

        # 主表单 - 放在中间
        st.subheader("📝 填写关怀信息")

        with st.form("care_form"):
            # 基本信息
            col1, col2 = st.columns(2)

            with col1:
                person_name = st.text_input(
                    "👤 关怀对象姓名 *",
                    placeholder="例如：小明",
                    help="你想要关怀的人的名字",
                )

            with col2:
                person_relation = st.text_input(
                    "💞 与TA的关系",
                    value="家人",
                    placeholder="例如：朋友、家人、同事",
                    help="你和关怀对象的关系",
                )

            location = st.text_input(
                "📍 TA所在的地点 *",
                placeholder="例如：北京、上海、成都",
                help="关怀对象当前所在的城市或地区",
            )

            recipient_email = st.text_input(
                "📧 接收邮件的邮箱 *",
                placeholder="example@email.com",
                help="关怀邮件将发送到此邮箱",
            )

            # 高级选项（可折叠）
            with st.expander("⚙️ 高级设置（可选）"):
                tone = st.selectbox(
                    "💬 语气风格",
                    options=["温暖关切", "亲密温柔", "轻松幽默", "正式礼貌"],
                    index=0,
                )

                care_topics = st.text_input(
                    "🎯 关怀主题",
                    value="天气变化、健康饮食",
                    placeholder="例如：天气变化、健康饮食、工作休息",
                    help="关怀邮件中想要提及的话题",
                )

            # 提交按钮
            submitted = st.form_submit_button(
                "💌 生成并发送关怀邮件", use_container_width=True, type="primary"
            )

            if submitted:
                if not (person_name and location and recipient_email):
                    st.error("⚠️ 请填写所有必需信息（标记 * 的字段）")
                else:
                    # 保存信息到 session state
                    st.session_state.care_info = {
                        "person_name": person_name,
                        "person_relation": person_relation
                        if person_relation
                        else "朋友",
                        "location": location,
                        "recipient_email": recipient_email,
                        "tone": tone if "tone" in locals() else "温暖关切",
                        "care_topics": care_topics
                        if "care_topics" in locals()
                        else "天气变化、健康饮食",
                    }
                    st.session_state.form_submitted = True
                    st.rerun()

    else:
        # 已提交表单，显示对话界面
        # 显示关怀对象信息
        care_info = st.session_state.care_info

        with st.container():
            st.markdown(f"""
            **📋 关怀信息总览**
            - 👤 关怀对象：{care_info["person_name"]} ({care_info["person_relation"]})
            - 📍 所在地点：{care_info["location"]}
            - 📧 接收邮箱：{care_info["recipient_email"]}
            """)

            col1, col2 = st.columns([3, 1])
            with col2:
                if st.button("🔄 重新填写", use_container_width=True):
                    st.session_state.form_submitted = False
                    st.session_state.care_messages = []
                    st.session_state.care_agent = None
                    st.rerun()

        st.divider()

        # 初始化 Agent（仅在第一次）
        if st.session_state.care_agent is None:
            # 构建关怀提示词
            care_prompt = build_care_prompt(
                person_name=care_info["person_name"],
                person_relation=care_info["person_relation"],
                location=care_info["location"],
                recipient_email=care_info["recipient_email"],
                tone=care_info["tone"],
                care_topics=care_info["care_topics"],
            )

            # 初始化新的关怀 Agent
            st.session_state.care_agent = init_care_agent(care_prompt)

            # 创建初始消息
            initial_message = f"请为我的{care_info['person_relation']} {care_info['person_name']} 生成并发送关怀邮件。"
            st.session_state.care_messages.append(
                {"role": "user", "content": initial_message}
            )

        # 显示对话历史
        for message in st.session_state.care_messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        # 处理 Agent 响应
        if st.session_state.care_agent and len(st.session_state.care_messages) > 0:
            last_message = st.session_state.care_messages[-1]

            # 只处理最后一条用户消息
            if last_message["role"] == "user":
                with st.chat_message("assistant"):
                    message_placeholder = st.empty()
                    tool_status_placeholder = st.container()

                    # 异步处理 Agent 响应
                    async def process_care_response():
                        messages = []
                        for msg in st.session_state.care_messages:
                            if msg["role"] in ["user", "assistant"]:
                                messages.append(
                                    Message(role=msg["role"], content=msg["content"])
                                )

                        assistant_response = ""

                        # 流式处理 Agent 响应
                        async for event in st.session_state.care_agent.run(
                            messages, stream=True
                        ):
                            if event.type == "content" and event.content:
                                assistant_response += event.content
                                message_placeholder.markdown(assistant_response + "▌")

                            elif event.type == "tool_call" and event.tool_call:
                                tool_name = event.tool_call["function"]["name"]
                                tool_args = event.tool_call["function"]["arguments"]

                                with tool_status_placeholder:
                                    # 默认收起工具调用日志
                                    with st.status(
                                        f"🔧 正在调用工具: {tool_name}", expanded=False
                                    ) as status:
                                        st.write("**参数:**")
                                        try:
                                            args_dict = json.loads(tool_args)
                                            st.json(args_dict)
                                        except:
                                            st.code(tool_args)

                            elif event.type == "tool_result" and event.tool_result:
                                tool_result = event.tool_result
                                tool_name = tool_result.get("name", "unknown")
                                result = tool_result.get("result")
                                is_error = tool_result.get("is_error", False)

                                with tool_status_placeholder:
                                    status_emoji = "✅" if not is_error else "❌"
                                    # 默认收起工具结果日志
                                    with st.status(
                                        f"{status_emoji} 工具 {tool_name} 执行{'失败' if is_error else '成功'}",
                                        expanded=False,
                                    ) as status:
                                        st.write("**结果:**")
                                        st.json(result)

                            elif event.type == "error" and event.error:
                                st.error(f"❌ 错误: {event.error}")
                                return None

                        # 完成后移除光标
                        if assistant_response:
                            message_placeholder.markdown(assistant_response)
                            return assistant_response
                        else:
                            return "抱歉，生成关怀邮件时出现问题。"

                    # 运行异步函数
                    response = asyncio.run(process_care_response())

                    # 保存助手回复
                    if response:
                        st.session_state.care_messages.append(
                            {"role": "assistant", "content": response}
                        )
                        st.rerun()


if __name__ == "__main__":
    main()
