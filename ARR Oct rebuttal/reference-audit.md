# AppraisalBench 本轮投稿参考文献核查

核查对象为 13636_AppraisalBench_A_Cogniti.pdf，第 9–11 页 References（行 634–829），同时检索了正文、表格和附录的作者–年份引文，并提取 PDF 中实际嵌入的外部链接。下表按投稿稿顺序排列。“相符”表示主要书目信息中未发现实质性出入。网页访问日期属于作者的实际访问记录，无法从当前网页反推。本次未修改论文源文件。

## 正文出现但文末缺失

第 2.2 节行 138–139 有三个作者–年份引用在参考文献中没有对应条目。请根据原始引用键恢复。以下是结合上下文定位的候选；其中 Poria 2019 单凭作者、年份无法唯一确定。

- **Demszky et al., 2020**。上下文谈情绪分类，对应候选为 [GoEmotions: A Dataset of Fine-Grained Emotions](https://aclanthology.org/2020.acl-main.372/)。
- **Poria et al., 2019**。若指多人对话情绪识别数据集，对应 [MELD](https://aclanthology.org/P19-1050/)。若原意是综述，请以原始引用键为准。
- **Poria et al., 2021**。上下文谈 emotion-cause recognition，高度吻合 [Recognizing Emotion Cause in Conversations](https://repository.sutd.edu.sg/esploro/outputs/journalArticle/Recognizing-Emotion-Cause-in-Conversations/9911384609846)。

## 逐条结果

| 稿件行 | 条目 | 核查结果及修改内容 | 来源 |
|---|---|---|---|
| 635 | Alibaba Cloud 2026a | Qwen-Plus 官方文档可定位。动态网页，保留真实访问日期。 | [记录](https://help.aliyun.com/en/model-studio/qwen-plus) |
| 638 | Alibaba Cloud 2026b | 原链接目前被重定向到模型总览。建议改用含具体模型说明或对应版本的官方页面。 | [记录](https://help.aliyun.com/en/model-studio/model-qwen3-max) |
| 641 | Bhattacharyya et al. | **姓名字段错误**。第五位作者印成 “Jr. Adams, Reginald B.”，应排成 Reginald B. Adams Jr.。BibTeX 可用 “Adams, Jr., Reginald B.”。2025 初稿，2026 有修订。 | [记录](https://arxiv.org/abs/2508.05880) |
| 646 | DeepSeek-AI 2026a | 官方变更日志确有 2026-07-31 Flash 更新，PDF 目前指向整个日志。 | [记录](https://api-docs.deepseek.com/updates/#2026-07-31) |
| 648 | DeepSeek-AI 2026b | 官方 V4 Preview Release 存在，发布日期为 2026-04-24。 | [记录](https://api-docs.deepseek.com/news/news260424/) |
| 651 | Dubey et al. | **作者名单错误且涉及版本**。v1 首位是 Dubey，v3 首位是 Grattafiori。稿件把 Grattafiori 列到末尾，且多个人名与两个版本都不符，如 Ahmad Al-Dahle、Aiesha Letman、Alan Schelten。选定版本后整条导入，并使正文作者与版本一致。 | [记录](https://arxiv.org/abs/2407.21783v1) · [对照](https://arxiv.org/abs/2407.21783v3) |
| 656 | Ellsworth & Scherer | 页码 572–595 相符。作者机构库记 2003，Oxford 页面标 2002-12-19。引用 2003 印本有依据，按使用的版本统一即可。 | [记录](https://repository.law.umich.edu/book_chapters/228/) · [对照](https://academic.oup.com/book/53964/chapter-abstract/422200035) |
| 661 | Feng et al. | 相符，SIGDIAL 2024，259–273。 | [记录](https://aclanthology.org/2024.sigdial-1.23/) |
| 668 | Gandhi et al. | **多个作者名错误，漏一人**。按顺序应为 Kanishk Gandhi、Zoe Lynch、Jan-Philipp Fränken、Kayla Patterson、Sharon Wambu、Tobias Gerstenberg、Desmond C. Ong、Noah D. Goodman。2024 初稿、2026 v3，年份应与所引版本一致。另可消除表 1 “Gandhi et al. (Gandhi et al., 2026)” 的重复。 | [记录](https://arxiv.org/abs/2409.11733) |
| 673 | Hofmann et al. 2021 | 相符，WASSA，160–170。 | [记录](https://aclanthology.org/2021.wassa-1.17/) |
| 681 | Hofmann et al. 2020 | 相符，COLING，125–138。 | [记录](https://aclanthology.org/2020.coling-main.11/) |
| 687 | Houlihan et al. | 相符，381(2251)，文章号 20220047。 | [记录](https://doi.org/10.1098/rsta.2022.0047) |
| 693 | Jain & Wallace | 相符，3543–3556。 | [记录](https://aclanthology.org/N19-1357/) |
| 700 | Jeon et al. | 作者和页码 14848–14869 相符。官方题名两处 “Going” 均以大写开头，可在 BibTeX 中保护大小写。 | [记录](https://aclanthology.org/2025.findings-emnlp.802/) |
| 708 | Ma et al. | 作者顺序、题名、文章号 102753 与出版社记录相符。 | [记录](https://doi.org/10.1016/j.inffus.2024.102753) |
| 713 | MiniMax | 与官方 M2.5 公告相符。 | [记录](https://www.minimax.io/news/minimax-m25) |
| 715 | Moonshot AI | 与官方 K2.5 技术博客相符。 | [记录](https://www.kimi.com/en/blog/kimi-k2-5) |
| 717 | Ong et al. | 相符，Cognition 143，141–162。 | [记录](https://doi.org/10.1016/j.cognition.2015.06.010) |
| 720 | OpenAI | 与 2024 年 GPT-4o System Card 相符。稿件标题已有可点击链接。 | [记录](https://openai.com/index/gpt-4o-system-card/) |
| 721 | Sabour et al. | **作者、题名、页码错误**。除首位作者外，稿件其余六位作者均不在原作署名中。正确题名为 EmoBench: Evaluating the Emotional Intelligence of Large Language Models，ACL 2024，Volume 1: Long Papers，5986–6004。按 ACL 官方 BibTeX 整条替换，完整姓名另见论文首页。 | [记录](https://aclanthology.org/2024.acl-long.326/) · [对照](https://aclanthology.org/2024.acl-long.326.pdf) |
| 729 | Saxe & Houlihan | 题名、作者顺序和 17:15–21 相符。原作第二作者署名 Sean Dae Houlihan，投稿稿缩写为 Sean D. Houlihan，可统一。 | [记录](https://doi.org/10.1016/j.copsyc.2017.04.019) |
| 732 | Scherer, Schorr & Johnstone | 相符，三人为编者。 | [记录](https://academic.oup.com/book/53557) |
| 735 | Scherer & Wallbott | 相符，66(2)，310–328。 | [记录](https://doi.org/10.1037/0022-3514.66.2.310) |
| 739 | Serrano & Smith | 相符，2931–2951。 | [记录](https://aclanthology.org/P19-1282/) |
| 744 | Shen et al. | 相符，23548–23563。 | [记录](https://aclanthology.org/2025.acl-long.1148/) |
| 751 | Skerry & Saxe | 相符，25(15)，1945–1954。 | [记录](https://www.sciencedirect.com/science/article/pii/S0960982215006740) |
| 754 | Smith & Ellsworth | 相符，48(4)，813–838。 | [记录](https://doi.org/10.1037/0022-3514.48.4.813) |
| 757 | Sun et al. | 作者、题名相符。“ArXiv preprint” 建议补 **arXiv:2605.17176**。 | [记录](https://arxiv.org/abs/2605.17176) |
| 762 | Tak et al. | 可定位，16(4)，2871–2880。 | [记录](https://doi.org/10.1109/TAFFC.2025.3581461) |
| 767 | Thejll-Madsen et al. | **补齐正式出版信息**。已有卷期和页码，17(3)，3626–3639。稿件原有 DOI 正确。 | [记录](https://doi.org/10.1109/TAFFC.2026.3702035) · [对照](https://murex.mahidol.ac.th/en/publications/a-systematic-evaluation-framework-on-emotion-inference-for-large-/) |
| 772 | Troiano et al. 2023 | 相符，Computational Linguistics 49(1)，1–72。 | [记录](https://aclanthology.org/2023.cl-1.1/) |
| 777 | Troiano et al. 2019 | 相符，4005–4011。 | [记录](https://aclanthology.org/P19-1391/) |
| 784 | Wegge et al. | 相符，25–32。 | [记录](https://aclanthology.org/2022.nlpcss-1.3/) |
| 791 | Weiner | 相符，92(4)，548–573。 | [记录](https://doi.org/10.1037/0033-295X.92.4.548) |
| 794 | Wiegreffe & Pinter | 相符，页码 11–20，题名里的两个 not 为原文。 | [记录](https://aclanthology.org/D19-1002/) |
| 801 | Yang et al. | **Qwen3 Technical Report 作者表错误**。官方排序以 An Yang、Anfeng Li、Baosong Yang、Beichen Zhang、Binyuan Hui 开头。稿件漏 Anfeng Li，从第四人起也大范围不合，应整体重新导入。 | [记录](https://arxiv.org/abs/2505.09388) |
| 808 | Yeo & Ong | 相符，150(12)，1440–1471。 | [记录](https://doi.org/10.1037/bul0000452) |
| 812 | Yeo & Jaidka | **补页码和出版信息**。ACL Findings 2025，26517–26525，Vienna，DOI 10.18653/v1/2025.findings-acl.1359。 | [记录](https://aclanthology.org/2025.findings-acl.1359/) |
| 817 | Zhan et al. | **页码和嵌入的 DOI 都错**。应为 14418–14446、10.18653/v1/2023.findings-emnlp.962。稿件的 .179 链接指向另一篇研究多跳推理的论文。 | [记录](https://aclanthology.org/2023.findings-emnlp.962/) · [对照](https://aclanthology.org/2023.findings-emnlp.179/) |
| 823 | Zhou et al. | 相符，13811–13833。 | [记录](https://aclanthology.org/2025.findings-emnlp.744/) |
