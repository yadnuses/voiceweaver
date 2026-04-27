#!/usr/bin/env python3
"""
AI配音导演 —— CLI入口

Usage:
    python -m src.main produce 剧本.yaml [--voice-id ID] [--mix]
    python -m src.main preview 剧本.yaml --scene 0 [--voice-id ID]
    python -m src.main test "台词文本" "导演指令" [--voice-id ID]

Environment:
    DASHSCOPE_API_KEY   百炼API Key（TTS合成必需）
    DEEPSEEK_API_KEY    DeepSeek API Key（剧本解析，可选）
    DEEPSEEK_MODEL      DeepSeek模型（默认deepseek-chat）
"""

import os
import sys
import argparse
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 添加src到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.director_engine import DirectorEngine


def get_api_key() -> str:
    """从环境变量获取DashScope API Key"""
    key = os.environ.get("DASHSCOPE_API_KEY")
    if not key:
        print("❌ 错误: 请设置环境变量 DASHSCOPE_API_KEY")
        print("   export DASHSCOPE_API_KEY=sk-xxxxx")
        print("   或在项目根目录创建 .env 文件")
        sys.exit(1)
    return key


def cmd_produce(args):
    """完整制作命令"""
    engine = DirectorEngine(
        api_key=get_api_key(),
        output_dir=args.output or "./output"
    )
    output = engine.produce(
        script_path=args.script,
        voice_id=args.voice_id,
        mix_down=args.mix
    )
    print(f"\n📁 所有文件已保存到: {args.output or './output'}")


def cmd_preview(args):
    """快速预览命令"""
    engine = DirectorEngine(
        api_key=get_api_key(),
        output_dir=args.output or "./output"
    )
    path = engine.preview(
        script_path=args.script,
        scene_index=args.scene,
        voice_id=args.voice_id
    )
    print(f"\n🎧 预览文件: {path}")


def cmd_test(args):
    """单句测试命令"""
    engine = DirectorEngine(
        api_key=get_api_key(),
        output_dir=args.output or "./output"
    )
    path = engine.quick_synthesize(
        text=args.text,
        instruction=args.instruction,
        voice_id=args.voice_id,
        output_file=args.output_file
    )
    print(f"\n🎧 测试文件: {path}")


def main():
    parser = argparse.ArgumentParser(
        description="AI配音导演 —— 让AI广播剧制作像写剧本一样简单",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 完整制作
  DASHSCOPE_API_KEY=sk-xxxxx python -m src.main produce 剧本.yaml --mix

  # 预览第一个场景
  python -m src.main preview 剧本.yaml --scene 0

  # 测试单句效果
  python -m src.main test "求你了。" "崩溃哽咽，尾音颤抖" --voice-id emogirl
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="可用命令")
    
    # produce 命令
    produce_parser = subparsers.add_parser("produce", help="完整制作剧本")
    produce_parser.add_argument("script", help="剧本YAML文件路径")
    produce_parser.add_argument("--voice-id", help="自定义音色ID")
    produce_parser.add_argument("--mix", action="store_true", help="生成混音总输出")
    produce_parser.add_argument("--output", "-o", help="输出目录")
    produce_parser.set_defaults(func=cmd_produce)
    
    # preview 命令
    preview_parser = subparsers.add_parser("preview", help="快速预览场景")
    preview_parser.add_argument("script", help="剧本YAML文件路径")
    preview_parser.add_argument("--scene", type=int, default=0, help="场景索引（默认0）")
    preview_parser.add_argument("--voice-id", help="自定义音色ID")
    preview_parser.add_argument("--output", "-o", help="输出目录")
    preview_parser.set_defaults(func=cmd_preview)
    
    # test 命令
    test_parser = subparsers.add_parser("test", help="单句快速测试")
    test_parser.add_argument("text", help="要合成的文本")
    test_parser.add_argument("instruction", help="导演指令")
    test_parser.add_argument("--voice-id", help="自定义音色ID")
    test_parser.add_argument("--output-file", help="输出文件路径")
    test_parser.add_argument("--output", "-o", help="输出目录")
    test_parser.set_defaults(func=cmd_test)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    args.func(args)


if __name__ == "__main__":
    main()
