# ARR Oct rebuttal 待办

- [ ] **Reviewer iLnb · Q1**　查找上一轮 prompt 消融的原始输出或服务器目录。如果能找回同一批 100 个 incongruent 样本在原始和删句 prompt 下的逐条预测，按样本 ID 对齐金标，计算各模型在两种条件下的 emotion-recognition accuracy。目前已核实的汇总表只记录 event-default 选择率。

### Reviewer iLnb · Q3　显式标签泄露检查

- [ ] 按正式评测 ID 对齐全部 1,046 段 Base 对话（congruent 771，incongruent 275）。只扫描 Experiencer 和 Responder 实际说的话，排除题干、选项、场景元数据和额外提示。
- [ ] 固定并保存词表。情绪侧包含七个类别名称、常见词形及明确列出的直接同义词；appraisal 侧覆盖六个维度的名称、别名和显式等级标注。用忽略大小写的整词匹配，保存样本 ID、金标、说话人和命中上下文。
- [ ] 按对话去重，分别报告 congruent 和 incongruent 的对话总数，以及命中任一情绪词、目标情绪词或 appraisal 术语的对话数和比例。将词表、分母和自动匹配结果（lexical matches）写回 A3。

### Reviewer iLnb · Q4　核验最终 SFT 的 seed-event 划分

- [ ] 从 direct-answer checkpoint 100 和 CoT checkpoint 200 的训练记录确认实际使用的训练、验证和测试文件（含两个测试条件），或找到对应的最终 seed 划分清单。若未单设验证集，明确记录。
- [ ] 将各 split 中的对话、变体和 appraisal 题映射回原始 seed event ID，分别检查 train/validation、train/test、validation/test 的 seed 交集，记录交集数量。训练与测试的比较同时覆盖 congruent 和 incongruent 测试集。
- [ ] 汇总每个 split 的独立 seed 数和各任务样本数，保存对应文件路径，将核验结果写入 A4。
