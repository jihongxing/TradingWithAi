AI 投资决策系统（基于开源框架整合）

本系统是一套面向量化投资的模块化 AI 决策平台，旨在通过人工智能与多智能体技术提升投资研究和交易效率。

数据层以 Qlib
 为核心，实现多市场行情数据的收集、清洗与特征工程，同时结合 Kronos
 的 K 线专用分词器，将 OHLCV 等连续数据量化为离散序列，为自回归 Transformer 模型提供高质量输入。

模型层使用 Kronos 进行价格和趋势预测，并借助 RD-Agent
 自动化模型训练、调优与策略迭代，形成闭环优化机制。

智能体策略层整合 TradingAgents-CN
 与 ValueCell
 的多智能体协作框架，将模型输出转化为可执行交易决策，同时嵌入风控约束（止损、仓位限制、最大回撤），支持策略回测和风险验证。

应用层通过 OpenStock
 可视化市场行情、策略信号和交易执行情况，提供模拟或实盘接口，确保操作透明可控。

整体系统设计强调模块化、自动化与可扩展性：数据、模型、智能体和可视化层相互独立，可根据市场类型或策略需求灵活升级。用户可从半自动每日筛选逐步过渡到全自动闭环决策，实现从数据采集、模型训练、策略生成，到回测验证与交易执行的一体化 AI 投资体系。


名词解释：
Qlib：Qlib is an AI-oriented Quant investment platform that aims to use AI tech to empower Quant Research, from exploring ideas to implementing productions. Qlib supports diverse ML modeling paradigms, including supervised learning, market dynamics modeling
https://github.com/microsoft/qlib

Kronos：A Foundation Model for the Language of Financial Markets
https://github.com/shiyu-coder/Kronos

ValueCell： ValueCell is a community-driven, multi-agent platform for financial applications.
https://github.com/ValueCell-ai/valuecell

RD-Agent：Research and development (R&D) is crucial for the enhancement of industrial productivity, especially in the AI era, where the core aspects of R&D are mainly focused on data and models. We are committed to automating these high-value generic R&D processes through R&D-Agent, which lets AI drive data-driven AI. 🔗https://aka.ms/RD-Agent-Tech-Report
https://github.com/microsoft/RD-Agent

OpenStock：OpenStock is an open-source alternative to expensive market platforms. Track real-time prices, set personalized alerts, and explore detailed company insights — built openly, for everyone, forever free.
https://github.com/Open-Dev-Society/OpenStock

TradingAgents-CN：基于多智能体LLM的中文金融交易框架 - TradingAgents中文增强版
https://github.com/hsliuping/TradingAgents-CN

OpenBB：Financial data platform for analysts, quants and AI agents.
https://github.com/OpenBB-finance/OpenBB