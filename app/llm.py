"""大模型调用封装：文本对话、千问 VL 图像识别。"""

from config import ConfigError, SYSTEM_PROMPT, vision_client


def vision_classify(image_url: str, prompt: str) -> str:
    """调用千问 VL 识别图片中的物品、材质、外观和污染情况。

    image_url 为 data URL（data:image/jpeg;base64,xxxx）。
    """
    try:
        client, model = vision_client()
    except ConfigError as exc:
        raise ConfigError(str(exc))

    messages = [
        {"role": "system", "content": "你是垃圾分类图像识别助手，只根据图片如实描述可见物品、"
         "材质、包装、是否含液体/油污/电池/尖锐边角等，不要编造图片里看不到的内容。"},
        {
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": image_url}},
                {"type": "text", "text": prompt or "请识别这张图片中的物品，并描述可用于垃圾分类判断的信息。"},
            ],
        },
    ]

    completion = client.chat.completions.create(
        model=model,
        messages=messages,
        stream=False,
    )
    return completion.choices[0].message.content.strip() or "（未识别到明确物品）"


def build_system_prompt() -> str:
    return SYSTEM_PROMPT
