# DESF 0.3.1-preprod — Agent Handoff / 上下文保真交接

> **接手入口。** 本文保留截至 2026-12-12 的 DESF 项目上下文、用户原始目标、设计推导、实际证据、失败、决策边界及后续操作。它不是新的运行时配置，也不是验收证书。先核对仓库中的冻结契约、代码及原始记录，再继续开发。不要仅依据本文摘要宣称某项能力已通过测试。

## 0. 当前状态与不可混淆的结论

- 项目：Dichen Evidence Selection Framework（DESF，谛辰证据筛选框架）。名称由前序讨论提出；核心目标来自用户。
- 基线：实现 `0.3.1-preprod`，冻结策略契约 `0.3.0-preprod`。
- 已提交的原始交付：[固定基线 9b032128a6a610d53c6a76e7f84ddba8a7055da7](https://github.com/immaotianyi/Cheap-ai-is-everything-free-is-better./tree/9b032128a6a610d53c6a76e7f84ddba8a7055da7/desf-preprod)；父提交为 `a08681bfc38cb6e0a77e3f9889c53fa08a6427eb`，交付提交仅增加 21 个 DESF 文件，不覆盖既有 PPT Infra。原始交付的 21 个 Git Blob SHA 已逐一与本地待传输文件匹配，并核对远端文件树。
- 结果标签：`HUMAN_REVIEW_PREPROD`，严格限于离线证据包审阅及生成**验证计划草案**。不意味着通用生产就绪，也不意味着可自动采用、安装、执行第三方项目或部署。
- 28 项本地测试通过；20/20 个预先冻结的作者定义契约场景通过；旧行为代理（legacy proxy）8/20，新版 20/20，零契约回归。**没有独立真实任务标注，也没有可执行的历史旧版系统；这不是实际检索召回率或生产质量提升 60 个百分点的证据。**
- 真实试点：17 个仓库、5 个能力类别、8 个固定提交的局部 E2 源码观察、68 个必核命题格（8 VERIFIED、60 UNKNOWN）。所有候选的采用状态均为 BLOCKED。实际独立运行上游项目数为 0。
- 原始在线采集超预算，`BLOCKED_BUDGET_OVERRUN`；离线反事实重放才阻止重复调用。不能删除、改写或隐瞒原始失败。
- 本轮迭代已停止：`STOP_BUDGET` 与 `STOP_META_BUDGET`。人工审批状态 `NOT_GIVEN`。下一轮必须是有新目标、独立预算、冻结契约的明确任务，不得继续无界递归。
- 本文件仅是文档追加：不改变原始测试、冻结输入、manifest、运行输出或验收状态。阅读日期与运行日期不同，不要把历史记录当作本次重新执行的测试。

**先读：[README.md](README.md) → [contract.json](contract.json) → [人工审阅包](results/run1/review_packet.md) → [readiness.json](results/run1/readiness.json) → [audit.json](results/run1/audit.json) → [dossier.json](results/run1/dossier.json)。**

## 1. 用户原始动机与连续上下文

下面保留与项目直接相关的用户原话；不包含无关个人资料、公司客户机密、私有仓库信息或其他会话上下文。

> “先从 Gold Star 开始，然后再到实际的这个代码的实质性证据……把这一个我们的这个筛选机制给泛化给量化给充分地补全一下……为什么要用这样的筛选，这样的筛选机制的优势是什么，这样的筛选机制具体是什么样……用我们的筛选机制去搜索，看能不能套出更优质的筛选机制的一些 infra。”

这里将 Gold Star 按当时讨论解释为 GitHub Star 社区信号，而不是已经通过质量认证的项目。用户强调广泛搜寻、深度源码研究、实质性证据与实际复用价值。不是仅按热度找热门项目，不是整理 README，也不是把很多开源项目机械拼装。

> “把我们已有的这套筛选机制反套回你刚刚去建立这套机制的筛选过程，看一下是否符合最终我们的筛选机制的筛选要求，还是说不满足筛选要求，具体哪里不满足（你要明确好逻辑，不要因为语义复杂就乱了）。”

这是反向审计要求：以新制定的标准 B 审计实际产生它的过程 A。A 满足 B 并不自动证明 B 最优；A 不满足 B 也不自动否定 B 的全部原则。分别核验过程合规、机制有效性与改进价值，不能循环论证。

> “如果不满足就分析为什么会有这些差异，这样子你就建立起了一轮inflection，我们要将这个inflection的动机和过程结合我们的筛选机制泛化+优化+最终内化到筛选机制里，筛选即是筛选外部，也是筛选内部，更是筛选‘筛选’这个动作本身。”

> “那你就开始把这一套机制转起来，但是不能无限的递归套娃，最终要有一个落点，就是达到我所定义的‘最初生产级（即有充分完整的实质性证据证明可以开始人工介入生成的预生产版本）’。”

用户的落点是**充分、完整的实质性证据支持人工开始介入**，而不是自动化生产的完美终态。当前交付自行将这个宽泛目标收窄为“离线人工审阅与验证计划草案”，这一范围是当前实现的边界，不能代表用户已授权真实生产接入或认可更广义的预生产能力。

### 为什么这个框架最初出现

最初在复盘 PPT 制作 Workflow（公开仓库中的 [Dichen Presentation Infra](../dichen-presentation-infra/)）时，发现优秀输出不等于生产系统成熟。过去的技术选型常用社区热度缩小范围，然后查看源码，缺少统一的验证和升级机制。用户希望把筛选抽离为可复用的基础能力，适用于 PPT、Agent、技术选型等不同领域。共同原则是先明确所需能力，再寻找并验证证据，最后才做采用决定；不同领域应使用不同的专门验收指标。

不要把 DESF 与 PPT Infra 混为一个运行时。当前 DESF 目录独立，未接入 PPT Master 或其他业务系统；下一次使用它筛选 PPT 相关能力时，应该用领域契约和真实页面评测，而不是自动修改现有 PPT 工具链。

## 2. 机制思想：筛选是一个有约束的选择过程

核心原则：**Star 决定优先研究谁，证据决定相信什么，实验决定采用什么。**

三层共用同一种选择能力：

| 层级 | 对象 | 目标 |
|---|---|---|
| L0 外部筛选 | 技术、产品、模型、论文、代码、素材 | 判断哪个候选最值得验证或采用 |
| L1 内部筛选 | 检索式、证据、判断、工具调用、试验、继续/停止 | 判断当前最有信息价值的动作 |
| L2 元筛选 | 筛选权重、流程、停止策略、评测、改进候选 | 判断哪一种筛选方法值得被保留或更新 |

三种不同评价不可混合成一个总分：

1. 搜索优先级：低成本信号决定研究顺序，而非是否采用。
2. 证据质量：核验粒度是具体命题，不是项目整体。区分真实、相关、独立、可复现和证据等级。
3. 采用价值：业务契合、可靠性、成本、维护、风险等均应以实际对照为基础；安全、许可、必要功能、授权等硬门禁不可被高总分抵消。

证据等级沿用冻结契约：E0 声明；E1 文档；E2 实现源码；E3 测试材料（未必运行）；E4 实际执行；E5 同条件业务对照；E6 运行环境长期/运营证据。等级不是万能可信度分数；必须额外记录命题、上下文、版本、定位、适用范围、反证与限制。UNKNOWN 不等于 FAILED，更不等于 VERIFIED。必核项不能未经契约修订被标 NOT_APPLICABLE。

### Inflection：从差异到经验证的内化

用户采用 Inflection 一词（不要改名后丢失其定义）。它不是普通反思，也不是让 AI 写一份自我评价。

```text
冻结预期 / 验收目标
  → 观察实际结果与原始事件
  → 量化差异、保留失败
  → 根因假设（区分机制 / 执行 / 工具 / 环境；标明未证实）
  → 生成多个可比较的改进候选
  → 使用筛选机制筛选改进候选
  → 对照和回归验证；未改善则保留旧版本
  → 内化到可执行规则、代码、测试或受治理的经验
  → 在下一轮验证复发率、改善与成本
```

只有最后实际改变后续行为，才算完成内化。提示词改进、反思报告与测试代码存在，不足以证明生产行为已经改善。选行动可以参考预期信息增益减去成本和风险，但未实测参数仅是假设；不得因此跳过强制门禁。必须保留探索和反证通道，避免已发现的支持证据强化原有偏见。

稳定约束：禁止伪造证据；禁止隐瞒失败；未知不得算通过；不可事后修改当轮标准；不得未经授权采用或执行。可演化策略：查询策略、排序、探索比例、工具分配、停止条件、评分权重、验证方法。稳定约束若需改变，另起授权、契约版本及评测，不能为了过门禁临时放宽。

避免无限递归：以冻结的外部任务目标、可复核的独立评测、关键质量底线和有限预算停止。将“优化筛选器”视作有预算的候选改进，绝不是再次无限生成新的筛选器。用 M_t 执行、审计差异、提出 M_{t+1}，只有通过预定义评测才允许进入下一轮。无法证明更好则保留 M_t，并明确移交。

## 3. 前序研究与反向审计：哪些话已经被降级

第一次研究（DESF V0.1 概念阶段）按会话当时的统计口径报告 19 个有元数据的仓库、12 个读过部分源码的项目、2 个查看过测试材料的项目、0 个独立执行、0 组业务对照。该统计是历史工作记录，不是当前 17 项试点的分母。前序 GitHub URL 搜索五组请求失败，搜索主要靠已知项目及定向检索。

反向套用所提出的 DESF 标准后，结论是**不满足最终选型与采用要求**，并不是“已经找到最优 Infra”：

- 需求类别有划分，但事先未冻结原子能力和验收；搜索覆盖未证明。
- 获取社区数据却没有实际百分位量化与名额控制；70/20/10 未执行。
- 局部源码并不证明端到端功能、运行可靠性或适合业务；没有完整命题账本。
- 没有独立运行、安全/许可证兼容审计、竞争实验、实际采用价值评分。
- 没有边际收益/停止抽查，新增组件的价值未做消融实验。
- 主观权重、相关指标重复、单轴证据等级、主动学习偏差、同一作者自评等是机制自身待修正问题。

前序关于 ASReview、Scorecard、SAFE、Inspect AI、GEPA 等的“建议吸收/采用”均已降级为**源码支持的候选机制或待验证项目**。任何上游均未正式采用。组件功能存在 ≠ 实现有效 ≠ 适合本任务 ≠ 优于基线 ≠ 集成后组合更好。

当前版本吸收的是问题拆解及部分工程原则的自研确定性实现，**没有安装或集成上述项目的运行时**。主动学习训练、LLM 原子命题生成、自动 GitHub 检索、安全扫描、真正的反思优化器皆非当前已完成能力。

## 4. 当前运行契约与实现

冻结配置直接以 [contract.json](contract.json) 为准：

| 项 | 当前值 |
|---|---|
| 搜索预算 | 12 次预占槽位 |
| 候选审查上限 | 24 |
| 迭代上限 | 2 个记录迭代 |
| 元机制更新上限 | 1 |
| 名额比例 | community 70% / relevance 20% / explore 10% |
| 初筛权重 | Stars 50% / Forks 15% / 有效维护 15% / Subscribers 10% / 生态采用 10% |
| 必核命题 | capability / licence / security / integration |
| 版本准入 | 严格净改善且不能产生已通过场景的回归 |
| 交付 | 离线人工审阅包，验证计划草案；自动采用、第三方执行、部署一律禁止 |

权重和比例是未校准初值。排名限同能力类别，midrank ties；缺失指标产生可能区间，而非凭空补分。GitHub `subscribers_count` 是真正订阅数，不重复把 watchers_count 当成独立信号。push 日期不等于有效维护；本试点 maintained 和 adoption 设 UNKNOWN，两者合计缺失 25% 权重。relevance 是作者给定的 0–4 序数，未校准。社区排名用区间下界，不是“质量分”。

`review_queue` 先保留 explore/relevance 名额，再分配 community（避免高热度耗尽名额）；按最大余数分配整数名额。探索为固定种子哈希选择，相关性为作者序数排序，社区排序平衡类别并按下界择优，最终输出社区优先的顺序。**这不是已训练的主动学习，也不是线上真正按排序后再去取代码的前瞻试验。** 候选源代码证据在本地排序器完成前已经收集；本试点是回放。

`Budget.reserve` 在拟调用外部工具前预占；空查询、归一化重复查询、超预算拒绝；归一化折叠空格与大小写。失败的已占槽不退还。当前没有外部 adapter、持久化跨进程预算或并发生产保障；实际采集不是由该控制器实时拦截。

### 文件与函数导航

| 文件 | 角色 |
|---|---|
| [desf/core.py](desf/core.py) | 确定性执行核心：`frozen`、`Budget.reserve`、`normalize_claims`、`stop`、`promote`、`release`、`benchmark`、`priority`、`review_queue`、`evidence_records`、`build_dossier`、`chain`、`audit`、`approval` |
| [desf/__main__.py](desf/__main__.py) | CLI：run / verify / probe / draft；run 调用新 Python 进程重算及 unittest；输出完整 run 包 |
| [contract.json](contract.json) / [fixtures/frozen_cases.json](fixtures/frozen_cases.json) | 冻结契约与 20 个作者定义的负向/契约场景 |
| [fixtures/candidates.tsv](fixtures/candidates.tsv) | 17 个真实仓库的离线元数据；作者相关性标注 |
| [evidence/acquisition.json](evidence/acquisition.json) | 原始查询、实际超预算、采集工具限制、未穷尽候选范围 |
| [evidence/claims.json](evidence/claims.json) | 8 条具体 E2 观察，固定 commit/path/行号/blob SHA/片段/局限 |
| [tests/test_core.py](tests/test_core.py) | 冻结案例与边界回归，共 28 项 unittest |
| [results/run1/](results/run1/) | 原始只读复现与人工接手证据包：dossier、audit、benchmark、events、readiness、manifest、test.log、review_packet、review_receipt_template |

完整文件 SHA-256 在 [manifest.json](results/run1/manifest.json)。冻结契约 SHA-256 为 `33bc7c53ffbea3199960fdfb30df6fcd0959057350f05e67a32bb9362aa0bcc2`；冻结案例 SHA-256 为 `41b042c26f474abe461cdbd97dcc310d7cf9973f8f7eaaae8f29a40941fc3d19`。不要更改基线哈希以掩盖回归。要变更契约需新版本、新记录、新测试，而不是覆盖 run1。

哈希、事件链和 fresh-process replay 证明本地文件一致性及确定性，不证明上游原始证据真实性、签名、不可篡改性或真实审核人身份。当前导入器每仓库仅一条局部 E2 记录；它检查定位格式与内容存在，不验证整份上游 blob。完整源文件应在实际验证时重新取回与检查。verify 会验证原始文件集合、哈希、重建确定性 dossier/benchmark/audit 和部分状态关系；不会替代新的 run，也不等于重新执行全部测试或对有写权限的对手提供安全防护。

## 5. 固定真实候选的代码证据及未验证范围

以 [review_packet](results/run1/review_packet.md) 与 [claims](evidence/claims.json) 为准。以下 8 条都是局部观察，不是仓库级验收。

| 候选 | 局部证据 | 要警惕的边界 |
|---|---|---|
| [ASReview learner](https://github.com/asreview/asreview/blob/c1d7dee08da4b083c713340127e571fded2046b1/asreview/learner.py#L159-L186) | 可选样本权重、分类器 fit、概率排序 | 适用于主动学习研究；对软件候选的效果未知 |
| [DeepMind SAFE](https://github.com/google-deepmind/long-form-factuality/blob/9d27158d198ced0a9d8271a80147cae580614601/eval/safe/search_augmented_factuality_eval.py#L145-L186) | 原子事实逐条评级与重试 | 重试耗尽的事实可能未加入 checked_statements；不能漏分母 |
| [FActScore](https://github.com/shmsw25/FActScore/blob/f28272deffcf33efc1f1117d5479c10bb75221a9/factscore/factscorer.py#L65-L81) | 命名知识源、文档库、检索缓存 | 未实测事实核验准确率 |
| [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai/blob/41bccc80779ba2d7c9ad32d93f3a02277439989f/src/inspect_ai/_eval/evalset.py#L337-L365) | eval_set 的日志/重试/沙箱/检查点/审批配置入口 | 接口存在不是沙箱隔离或恢复实测 |
| [Promptfoo](https://github.com/promptfoo/promptfoo/blob/9d994e6532876b42343fe778444d183e983cb7d3/src/assertions/index.ts#L127-L161) | Trace-aware 断言类型，嵌套断言检查 | 未实测评测正确性、误报或运行 |
| [OpenSSF Scorecard](https://github.com/ossf/scorecard/blob/315fcf486ec33d15721263037cf7d5394251e386/checks/evaluation/dangerous_workflow.go#L25-L62) | 危险工作流评分；缺工作流 inconclusive；非法探针 error | 此片段为评分策略，不证明候选依赖安全 |
| [StarScout](https://github.com/hehao98/StarScout/blob/a912ed5f3d8601ff35b747a13024aef20eaa7622/scripts/local/sql/dagster/stg_all_repos_with_low_activity_stars.sql#L12-L42) | 按时间窗识别低活动账户并统计仓库 Star | 低活动不是虚假 Star 的确定证明；未执行检测 |
| [GEPA](https://github.com/gepa-ai/gepa/blob/a1c0d0339aaac1b547448c3b7f0aa7eab63ecc47/src/gepa/strategies/acceptance.py#L45-L66) | 子样本得分之和严格改善才接受 | 子样本改善并不等于独立任务泛化；未运行 GEPA |

9 个 HOLD_UNKNOWN：google/osv-scanner、ChaokunHong/MetaScreener、harbor-framework/harbor、som-shahlab/factehr、bwallace/citation-screening、aquasecurity/chain-bench、THUDM/AgentBench、mbzuai-nlp/fire、coleygroup/molpal。

前序补充研究还观察过 STORM 的多视角提问、GPT Researcher 的来源筛选及其失败回退（不能把失败回退的原始来源视为已验证）、SWE-bench 的 FAIL_TO_PASS/PASS_TO_PASS、ORT 的许可规则检查。它们不在当前 17 项试点中，不得偷偷加到其证据分母。可参考此前研究的入口，若需选用必须重新取得精确源码与运行证据。

没有必要把这些框架都装进 DESF。优先检验能否以最小增量获得同等效果；任何直接复用须检查许可与传递依赖。尤其不要把较高 Star、学术发表或作者测试成绩作为最终采用门禁的替代物。

## 6. 已闭环的三个 Inflection 及其严格边界

真实原始记录：[audit.json](results/run1/audit.json)。

| ID | 差异 / 根因假设 | 被选择的改进 | 实际验证 / 边界 |
|---|---|---|---|
| I001 | 13 次搜索调用、12 个唯一查询、预算 12；一次重复；缺前置预占与预算口径不清 | 选前置确定性预占，而非仅提示词或事后记录 | 原序列重放放行 12、拒绝重复 1；C05–C08/C20；历史超限保持 BLOCKED；live adapter 未实现 |
| I002 | 前序只报告正向源码，缺全命题分母；可能因字段可选及缺覆盖约束 | 强制全命题账本及必填字段校验 | 17×4=68，8 局部 VERIFIED、60 UNKNOWN；license/security/integration 全 UNKNOWN；E2 不能升级为 E4 |
| I003 | 无旧版可执行比较器，过早提出架构；无升级回归与停机约束 | 冻结 20 案例、旧行为代理、无回归升级门禁，限制一次元更新 | 8/20→20/20、0 回归，ACCEPT_FOR_NEXT_RUN 仅对契约测试成立；非独立实际筛选优越性证明 |

原始线上检索：本轮 12 个不同查询、13 次调用；读取 16 个完整元数据成功，GEPA 的 1 条元数据来自前序，固定源码片段在本轮重取。计划 24 仓库的元数据读取因工具调用上限在 16 个成功后停止，未完成的 8 个刷新未冒充成功。查询分页没有穷尽。容器网络/DNS 阻止下载外部项目。实际源码均来自连接器，片段手工转录入账。

当前用两个记录迭代交代原过程与离线重放，而非自动搜索优化两轮；审计条目中的根因是解释假设，不是因果实验。所有这些限制都属于待续工作，而不是需要被报告隐藏的问题。

## 7. 操作者从干净环境复现

Python 3.10+、标准库，无 API key、无第三方依赖。固定提交优先；如果当前 main 已推进，先查看 diff，勿把其他版本与本次证据混用。

```sh
git clone https://github.com/immaotianyi/Cheap-ai-is-everything-free-is-better..git
cd Cheap-ai-is-everything-free-is-better.
git rev-parse HEAD
cd desf-preprod
python -B -m desf verify --run results/run1
python -B -m unittest discover -s tests -v
python -B -m desf run --out results/operator-replay-001
python -B -m desf verify --run results/operator-replay-001
```

实际目录名由 clone 决定；也可从已有本地仓库直接进入 desf-preprod。新 run 必须使用不存在或空的目录；保留 run1，不要覆盖。预期 28 tests OK、20/20、8/20 代理、17/5/8/68、8/60，status=HUMAN_REVIEW_PREPROD；观察到差异时原样保存日志并停止，不要改测试让它通过。比较语义 JSON 与证据摘要，不要求包含运行时间的 test.log 在不同机器字节相同。

[readiness.json](results/run1/readiness.json) 中记录的独立新进程 canonical digest（不是文件原始字节 SHA）：
- audit: `c1bb1c5710dad31d309a1ed720b07a902b09c64a702b5a6ff7eb6de588ede458`
- benchmark: `65ed59c045abf3688ff57b1e42a0de7548550ab814d6037d8dfe2daeb8059030`
- dossier: `e11c2f03792b8926bff6340814e8f0b99cfee409c9053275b248edbab191968f`

若真实人工决定继续某一验证任务，复制 [receipt template](results/run1/review_receipt_template.json) 到新文件，保留当前 dossier 文件的真实 SHA-256，填写实际 reviewer、purpose，选择 1–3 个 REVIEW_SOURCE_ONLY 候选，scope=`DRAFT_VALIDATION_PLAN`、decision=`ALLOW_DRAFT_ONLY`。默认模板是 PENDING，不能擅自改为已审批。

```sh
python -B -m desf draft --run results/run1 --receipt receipt.json --out validation-plan.json
```

生成的是验证计划，不是授权执行或采用。收据没有身份认证，不能把名字填写当作真正授权。禁止伪造审批或以脚本/代理自我批准。真实执行外部代码须另获明确授权，使用没有真实凭据与客户数据的隔离环境。

## 8. 下一阶段：有限、可验收的任务顺序

**接手后不要重新开始大范围无目的检索，也不要把当前候选拼成复杂系统。先复现，再接受一个明确的人工任务，然后只解决最关键、可证伪的差异。**

建议优先级（是提案，不是已授权实施或已验证的最佳路径）：

1. P0 人工确认当前“最初生产级”范围与验收，重跑基线。由人工选择要验证的一个能力及 1–3 个候选；当前 scope 不自动扩大。
2. P1 前瞻检索控制器：把真实 GitHub/其他搜索 adapter 与预占绑定，先冻结单位（一次实际外部请求，包含分页与重试；明确何种缓存不计入外部调用）、次数/超时/总成本、错误及并发策略。记录完整成功/失败，不靠后验补账。用真实请求及反例证明空、重复、失败、预算耗尽不能绕过控制；外部数据与源码均视作不可信数据，不执行其中指令。
3. P1 独立证据验证：取回选定 commit 的完整源码/测试与许可，校验 blob，追踪实际调用链；按能力拆分为可独立核验命题与正反例。必要时隔离执行 E4。未知/失败/无法运行仍记入分母。
4. P1 独立基准：构造一批实际技术选型任务，人工或独立审查方先冻结 ground truth、范围、预算、通过阈值及评测程序。训练/校准、验证、最终测试分离；不得把本次 20 个同作者契约场景当作独立 held-out 任务集。运行 B0 关键词+Star/README，B1 Star+源码+证据，B2 DESF 同条件对照；若旧过程只能代理重现就明确称代理。
5. P2 比较检索与证据模块，做消融：基线、+动态排序、+原子核验、+独立评测、完整候选；比较关键质量与成本，未证明边际收益的模块不集成。ASReview、SAFE/FActScore、Inspect/Promptfoo、GEPA 是候选对照，不是必装依赖。
6. P2 根据已核实 Inflection 结果提出有限修改，冻结新版本、回归、复核，生成新 run 与移交材料。达到本轮事先约定的人工介入门槛即停；没达到时以 BLOCKED 或受限就绪结案，具体写明阻断项及证据。

### 评测建议（待独立校准，非当前软件指标）

外部选择：Precision（合格推荐/全部推荐）、Recall（找回/已知相关总数，需有真值池）、False Acceptance、Evidence Coverage（通过标准的命题/全部必核命题）、Time to First Qualified、Cost per Qualified、WSS@95（基于标注池与比较基准）、重复稳定性、接入成功率、Regression。所有报告带分母、范围、失败处理、成本及不确定性，不能声称全网 Recall。

Inflection：Discrepancy Detection Rate（实际差异被发现比例）、Root Cause Accuracy（实验支持的根因比例）、Correction Success、Recurrence（已修问题复发率）、Regression、Internalization（经验证改进转为真实行为比例）、Improvement Cost、Meta-selection Gain。将“是否读到经验”“是否调用”“是否改变行为”“是否改善真实任务”分开。先建立标签和历史比较器，不能直接创造漂亮数值。

停止：不可只以连续若干次未发现新项目证明完整；应检查必需能力覆盖、边际收益、预算、探索抽查和风险。在无法证明覆盖时，允许保留 UNKNOWN、交给人工。真实生产采用需另行门禁，包括许可兼容、依赖与安全、隔离运行、质量对照、回滚和人工授权。

## 9. 给接手 Agent 的工作准则

- 保持高 Star 优先与广泛技术探索并行，但明确类别、查询与覆盖边界；对于小众候选，记录为何例外和价值证据。
- 对本机已有代码、配置和记录优先做实质性检索，不根据 README 或对话摘要推断实现。用固定 SHA + 路径 + 行号 + 可复现命令/测试/结果报告；没有运行就写 NOT RUN。
- 不用复杂叙述、卡片、架构图的数量替代执行结果。用户重视实际工程价值、最小可行改造、充分验证、拒绝拼装、宁缺毋滥。
- 不为追求闭环把不可用工具、权限、依赖或成本问题悄悄隐藏；失败触发有边界的替代路径，仍无法做则明确记录。
- 必须持续审计自己的筛选行为；同时尊重预算和停机，不把元筛选变成无限递归。先确定契约再执行，不得修改历史失败和基线证据。
- 不在公共仓库注入密钥、客户资料、私有会话或未授权的公司内部资产。本文只保留与 DESF 任务直接相关的可公开项目交接上下文。
- 当前交付只是人工介入的受限离线版本。不要说“上游已接入”“AI 已自主进化”“已经生产可用”“已全网找出最优”或“用户已经批准”，除非之后拿到相应新证据。

**一句话接手：复现 0.3.1 基线 → 读取真实 dossier/audit → 经人工确认下一项原子任务 → 前瞻、独立、有限预算验证 → 仅将有证据的改进内化 → 达到冻结的人工作业门槛即停止。**

---
交接记录：2026-12-12。此文依据本会话用户公开项目要求及固定交付提交中的真实 README、contract、core、CLI、fixtures 和 run1 记录整理。历史运行成绩来自已提交的原始记录；编写本交接文件时未新增运行实验。新增本 Markdown 不改变原有 run 的文件哈希或验收判定。
