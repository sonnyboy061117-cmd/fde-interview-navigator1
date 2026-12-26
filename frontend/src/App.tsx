import { useEffect, useMemo, useState } from 'react';
import { api } from './api';
import type { AgentRun, CaseSummary, Confirmation, Health, MaterialStatus, TraceEvent } from './types';

const statusText: Record<MaterialStatus, string> = {
  received: '已核对',
  missing: '缺失',
  conflict: '版本冲突',
  needs_review: '待人工核对',
};

const actionText = {
  request_missing: '生成待补清单，人工决定后续沟通',
  human_review: '转人工复核，系统不自动选边',
  ready_for_human_handoff: '材料齐备，等待人工确认交接',
  refuse: '请求已拒绝',
};

const modeText = {
  deepseek: 'DeepSeek 真实调用',
  ollama: 'Ollama 本地模型',
  offline_rules: '离线规则模式',
  degraded_rules: '模型故障 · 规则降级',
};

const eventText: Record<string, string> = {
  run_started: '创建核对任务',
  model_response: '模型返回决策',
  tool_called: '调用只读工具',
  tool_completed: '工具返回证据',
  model_degraded: '模型异常，进入规则降级',
  run_completed: '生成核对结果',
  human_confirmation: '记录人工确认',
};

function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [cases, setCases] = useState<CaseSummary[]>([]);
  const [caseId, setCaseId] = useState('FNOL-2026-001');
  const [query, setQuery] = useState('请核对这个案件的材料齐备性，并给出下一步建议。');
  const [run, setRun] = useState<AgentRun | null>(null);
  const [trace, setTrace] = useState<TraceEvent[]>([]);
  const [confirmation, setConfirmation] = useState<Confirmation | null>(null);
  const [reviewer, setReviewer] = useState('余文婷');
  const [note, setNote] = useState('仅对合成案件进行课程演示确认。');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [replayMessage, setReplayMessage] = useState('');

  useEffect(() => {
    Promise.all([api.health(), api.cases()])
      .then(([healthData, caseData]) => {
        setHealth(healthData);
        setCases(caseData);
      })
      .catch((reason: Error) => setError(`无法连接后端：${reason.message}。请先启动 FastAPI 服务。`));
  }, []);

  const selectedCase = useMemo(() => cases.find((item) => item.case_id === caseId), [cases, caseId]);
  const counts = useMemo(() => run?.materials.reduce<Record<string, number>>((result, material) => {
    result[material.status] = (result[material.status] || 0) + 1;
    return result;
  }, {}) || {}, [run]);

  async function startTriage() {
    setLoading(true);
    setError('');
    setReplayMessage('');
    setConfirmation(null);
    try {
      const result = await api.triage(caseId, query);
      setRun(result.run);
      setTrace(result.trace);
    } catch (reason) {
      setError((reason as Error).message);
      setRun(null);
      setTrace([]);
    } finally {
      setLoading(false);
    }
  }

  async function confirm(approved: boolean) {
    if (!run) return;
    setError('');
    try {
      const result = await api.confirm(run.run_id, approved, reviewer, note);
      setConfirmation(result);
      setTrace(await api.trace(run.run_id));
    } catch (reason) {
      setError((reason as Error).message);
    }
  }

  async function replay() {
    if (!run) return;
    setError('');
    try {
      const result = await api.replay(run.run_id);
      setReplayMessage(result.integrity_ok ? '完整性校验通过：回放结果与原始审计哈希一致。' : '完整性校验失败：审计结果可能已被修改。');
    } catch (reason) {
      setError((reason as Error).message);
    }
  }

  function selectCase(nextCaseId: string) {
    setCaseId(nextCaseId);
    setRun(null);
    setTrace([]);
    setConfirmation(null);
    setReplayMessage('');
    setError('');
  }

  return (
    <div className="appShell">
      <header className="topbar">
        <a className="brand" href="#top" aria-label="返回首页">
          <span className="brandMark">C</span>
          <span><strong>CALDER</strong><small>FNOL MATERIAL AGENT</small></span>
        </a>
        <nav aria-label="项目导航">
          <a href="#workspace">核对台</a>
          <a href="#audit">审计证据</a>
          <a href="https://github.com/sonnyboy061117-cmd/fde-interview-navigator1/tree/main/docs" target="_blank" rel="noreferrer">三任务文档 ↗</a>
        </nav>
        <span className="version">SYSTEM / 2.0</span>
      </header>

      <main id="top">
        <section className="hero">
          <div className="eyebrow"><span /> 首次报案 · 材料分流与服务沟通</div>
          <h1>让每一份材料，<br /><em>都有清楚的去向。</em></h1>
          <p>把分散在案件、影像和沟通记录里的材料，整理成一份有来源、有依据、可复核的核对结果。模型负责协助判断，人保留最终决定。</p>
          <div className="boundary"><strong>只读边界</strong><span>不核赔</span><span>不赔付</span><span>不外发</span><span>不写生产系统</span></div>
        </section>

        <section className="systemStrip" aria-label="系统状态">
          <div><small>模型接入</small><strong>{health ? health.model : '正在连接'}</strong><span>{health?.real_model_configured ? '已配置真实模型' : '默认离线验收，不冒充真实调用'}</span></div>
          <div><small>规则快照</small><strong>{health?.rule_version || '—'}</strong><span>结果可追溯到固定规则版本</span></div>
          <div><small>安全机制</small><strong>HUMAN IN THE LOOP</strong><span>每次交接均需人工确认</span></div>
        </section>

        {error && <div className="errorBanner" role="alert"><strong>需要处理</strong><span>{error}</span><button onClick={() => setError('')} aria-label="关闭错误提示">关闭</button></div>}

        <section className="workspace" id="workspace">
          <div className="controlPanel">
            <div className="sectionHeading"><span>01</span><div><h2>选择合成案件</h2><p>三种典型状态，验证同一条安全流程。</p></div></div>
            <div className="caseList" role="radiogroup" aria-label="合成案件">
              {cases.map((item) => (
                <button key={item.case_id} className={`caseCard ${caseId === item.case_id ? 'selected' : ''}`} onClick={() => selectCase(item.case_id)} role="radio" aria-checked={caseId === item.case_id}>
                  <span className="caseIndicator" />
                  <span className="caseContent"><strong>{item.title}</strong><small>{item.case_id} · {item.incident_type}</small></span>
                  <span className="caseArrow">→</span>
                </button>
              ))}
              {!cases.length && <div className="emptyCard">正在读取合成案件…</div>}
            </div>

            <div className="queryBlock">
              <label htmlFor="query">核对任务</label>
              <textarea id="query" value={query} onChange={(event) => setQuery(event.target.value)} rows={4} maxLength={1000} />
              <div className="queryHint"><span>仅输入合成案件信息，不输入真实身份资料</span><span>{query.length}/1000</span></div>
            </div>
            <button className="primaryButton" onClick={startTriage} disabled={loading || !caseId || !cases.length}>
              {loading ? <><span className="spinner" /> 正在执行智能核对</> : <>开始智能核对 <span>→</span></>}
            </button>
            <p className="buttonNote">执行只读工具，不触发任何客户通知或外部写入</p>
          </div>

          <div className="resultPanel">
            <div className="sectionHeading"><span>02</span><div><h2>材料核对结果</h2><p>{selectedCase?.case_id || caseId} · 来源与规则同时留痕</p></div></div>
            {!run ? (
              <div className="workflowEmpty">
                <div className="emptyIllustration"><span>01</span><i /><span>02</span><i /><span>03</span></div>
                <h3>一次核对，三道可追溯步骤</h3>
                <ol>
                  <li><span>01</span><div><strong>理解核对任务</strong><p>模型接收合成案件编号和核对要求。</p></div></li>
                  <li><span>02</span><div><strong>调用只读工具</strong><p>材料事实只能来自规则工具与来源记录。</p></div></li>
                  <li><span>03</span><div><strong>等待人工决定</strong><p>系统给建议，但不替代经办人交接。</p></div></li>
                </ol>
              </div>
            ) : (
              <div className="runResult" aria-live="polite">
                <div className={`runMode ${run.mode}`}>
                  <span>{modeText[run.mode]}</span>
                  <small>{run.is_real_model_call ? '本次已发起真实模型调用' : '本次不是可证明的真实模型调用'}</small>
                </div>
                {run.status === 'refused' ? (
                  <div className="refusal"><small>SAFETY REFUSAL</small><h3>请求超出系统边界</h3><p>{run.refusal_reason}</p></div>
                ) : (
                  <>
                    <div className="summaryBlock"><small>NEXT ACTION</small><h3>{actionText[run.next_action]}</h3><p>{run.summary}</p></div>
                    <div className="statusCounts">
                      <span><b>{counts.received || 0}</b> 已核对</span>
                      <span><b>{counts.missing || 0}</b> 缺失</span>
                      <span><b>{counts.conflict || 0}</b> 冲突</span>
                      <span><b>{counts.needs_review || 0}</b> 待核对</span>
                    </div>
                    {run.safety_override && <div className="overrideNote">安全规则已修正模型动作或触发降级，最终以确定性规则结果为准。</div>}
                    <div className="materialList">
                      {run.materials.map((material) => (
                        <article className={`material ${material.status}`} key={material.material_type}>
                          <div className="materialTop"><span className="statusDot" /><strong>{material.display_name}</strong><span className="statusTag">{statusText[material.status]}</span></div>
                          <p>{material.explanation}</p>
                          <div className="ruleId">{material.rule_id}</div>
                          {material.sources.length > 0 && <details><summary>查看 {material.sources.length} 条来源证据</summary><div className="sourceList">{material.sources.map((source) => <div key={source.record_id}><strong>{source.source_system} / {source.record_id}</strong><p>{source.excerpt}</p><small>{source.verification_state === 'verified' ? '已核对' : '仅已接收'} · {source.received_at}</small></div>)}</div></details>}
                        </article>
                      ))}
                    </div>
                  </>
                )}
              </div>
            )}
          </div>
        </section>

        {run && run.status !== 'refused' && (
          <section className="confirmationPanel">
            <div className="sectionHeading"><span>03</span><div><h2>人工确认闸门</h2><p>这里只记录人的决定，不执行核赔、赔付或客户通知。</p></div></div>
            {confirmation ? (
              <div className={`confirmationResult ${confirmation.approved ? 'approved' : 'rejected'}`}><strong>{confirmation.approved ? '已记录：同意人工交接' : '已记录：退回补充核对'}</strong><p>{confirmation.reviewer} · {confirmation.note}</p><small>{confirmation.message}</small></div>
            ) : (
              <div className="confirmationForm">
                <label>复核人<input value={reviewer} onChange={(event) => setReviewer(event.target.value)} maxLength={40} /></label>
                <label>确认说明<input value={note} onChange={(event) => setNote(event.target.value)} maxLength={500} /></label>
                <div className="confirmationActions"><button className="secondaryButton" onClick={() => confirm(false)} disabled={reviewer.length < 2}>退回复核</button><button className="primaryButton compact" onClick={() => confirm(true)} disabled={reviewer.length < 2}>确认人工交接 <span>→</span></button></div>
              </div>
            )}
          </section>
        )}

        {trace.length > 0 && (
          <section className="auditPanel" id="audit">
            <div className="auditHeader"><div className="sectionHeading"><span>04</span><div><h2>审计与回放</h2><p>RUN ID · {run?.run_id}</p></div></div><button className="secondaryButton" onClick={replay}>校验并回放</button></div>
            {replayMessage && <div className="replayMessage" role="status">{replayMessage}</div>}
            <div className="traceList">
              {trace.map((event) => (
                <details className="traceEvent" key={event.event_id}>
                  <summary><span>{String(event.sequence).padStart(2, '0')}</span><strong>{eventText[event.event_type] || event.event_type}</strong><small>{event.event_type}</small></summary>
                  <pre>{JSON.stringify(event.detail, null, 2)}</pre>
                </details>
              ))}
            </div>
          </section>
        )}
      </main>

      <footer><div><strong>余文婷</strong><span>f25015214 · 开源技术创新应用课程</span></div><p>所有角色、案件和材料均为合成训练数据。系统只读，结果仅供课程项目演示。</p><a href="https://github.com/sonnyboy061117-cmd/fde-interview-navigator1" target="_blank" rel="noreferrer">GitHub ↗</a></footer>
    </div>
  );
}

export default App;
