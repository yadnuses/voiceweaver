"""
音色语义匹配器

利用LLM的语义理解能力，根据角色描述从音色库中选择最佳匹配。

核心思想:
- 不依赖简单的关键词匹配（如"温柔"!= "温暖"，但LLM知道它们是相近的）
- 让LLM理解角色的整体画像，再与音色的多维标签进行综合比较
- 返回匹配结果时附带推荐理由，方便用户理解和调整
"""

import json
from typing import List, Optional, Tuple
from ..llm.llm_engine import LLMEngine, LLMMessage
from .voice_library import VoiceLibrary, VoiceEntry


class VoiceMatcher:
    """音色语义匹配器"""

    def __init__(self, llm_engine: LLMEngine, voice_library: VoiceLibrary):
        """
        Args:
            llm_engine: LLM引擎实例（用于语义匹配）
            voice_library: 音色库实例
        """
        self.llm = llm_engine
        self.library = voice_library

    def match(self, character_description: str, top_k: int = 3) -> List[Tuple[VoiceEntry, str, int]]:
        """
        为角色描述匹配最佳音色

        Args:
            character_description: 角色声音画像描述
            top_k: 返回前N个匹配结果

        Returns:
            List[(VoiceEntry, 推荐理由, 匹配度分数0-100)]
        """
        # 1. 获取候选音色（基于简单规则预筛选，减少LLM输入量）
        candidates = self.library.get_candidates(character_description, top_k=15)

        if not candidates:
            return []

        if len(candidates) <= top_k:
            # 候选很少，直接返回（无需LLM）
            return [(c, f"基于性别/年龄筛选的候选音色: {c.name}", 70) for c in candidates]

        # 2. 构建LLM提示词
        system_prompt = """你是一位专业的配音导演，精通音色匹配。

你的任务是根据角色描述，从候选音色中选出最适合的3个，按匹配度排序。

## 匹配维度（按优先级）
1. 性别一致（硬性要求）
2. 年龄段接近
3. 性格气质契合（最关键）
4. 声线特征匹配
5. 整体氛围协调

## 输出JSON格式
{
  "matches": [
    {
      "voice_id": "音色ID（如 zhiyuan, zhichu 等）",
      "match_score": 95,
      "reason": "具体推荐理由，说明为什么这个音色适合这个角色"
    }
  ]
}

注意:
- voice_id 必须是候选音色列表中的ID字段，不能是名称
- match_score范围0-100
- reason要具体，说明哪些特征匹配
- 如果角色描述模糊，优先选择通用性强的音色"""

        # 构建候选音色描述
        candidate_desc = []
        for i, c in enumerate(candidates):
            candidate_desc.append(f"{i+1}. {c.to_summary()}")

        candidates_text = "\n".join(candidate_desc)
        user_prompt = f"""角色描述: {character_description}

候选音色:
{candidates_text}

请从候选音色中选出最匹配的3个，按JSON格式输出。"""

        # 3. 调用LLM
        try:
            response = self.llm.chat(
                messages=[
                    LLMMessage(role="system", content=system_prompt),
                    LLMMessage(role="user", content=user_prompt)
                ],
                temperature=0.1,
                response_format={"type": "json_object"}
            )

            parsed = json.loads(response.content)
            matches = parsed.get("matches", [])

            # 4. 组装结果
            results = []
            seen = set()
            for m in matches[:top_k]:
                vid = m.get("voice_id", "")
                if vid in seen:
                    continue
                seen.add(vid)

                entry = self.library.get(vid)
                # Fallback: 如果按ID找不到，尝试按名称查找
                if not entry:
                    for v in self.library.list_all():
                        if v.name == vid or vid in v.name:
                            entry = v
                            break

                if entry:
                    score = min(100, max(0, m.get("match_score", 70)))
                    reason = m.get("reason", f"推荐音色: {entry.name}")
                    results.append((entry, reason, score))

            return results

        except Exception as e:
            # LLM匹配失败，回退到简单规则
            print(f"LLM音色匹配失败，使用回退模式: {e}")
            return [(c, f"回退匹配: {c.name}", 60) for c in candidates[:top_k]]

    def match_single(self, character_description: str) -> Optional[Tuple[VoiceEntry, str, int]]:
        """
        匹配单个最佳音色

        Returns:
            (VoiceEntry, 推荐理由, 匹配度分数) 或 None
        """
        results = self.match(character_description, top_k=1)
        return results[0] if results else None

    def match_for_characters(self, characters: dict) -> dict:
        """
        批量为多个角色匹配音色

        Args:
            characters: {角色名: 描述字符串}

        Returns:
            {角色名: {"voice_id": ..., "voice_name": ..., "reason": ..., "score": ...}}
        """
        results = {}
        for name, desc in characters.items():
            match = self.match_single(desc)
            if match:
                entry, reason, score = match
                results[name] = {
                    "voice_id": entry.id,
                    "voice_name": entry.name,
                    "reason": reason,
                    "score": score,
                    "engine_params": entry.engine_params,
                }
            else:
                results[name] = {
                    "voice_id": None,
                    "voice_name": None,
                    "reason": "未找到匹配音色",
                    "score": 0,
                    "engine_params": {},
                }
        return results
