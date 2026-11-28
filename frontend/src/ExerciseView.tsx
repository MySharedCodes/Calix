import { useEffect, useRef, useState } from 'react';
import { LoaderCircle, ScanText } from 'lucide-react';
import { exerciseInstalled, modelExercise, type ExerciseModel } from './api';
import type { NotebookFile } from './types';
import { t } from './i18n';
import './exercise-view.css';

export const exerciseTitle = '识别问题，生成.cixnb';
const messages: Record<string, string> = {
  out_of_scope: '超出训练集范围，请使用外部AI工具制作.cixnb算例',
  uncertain_model: '无法可靠建模，请检查题目的已知条件和单位。',
  model_unavailable: 'AI 习题识别组件不可用。请运行 Calix 安装程序并勾选 AI 习题识别。',
  exercise_busy: '正在识别另一道题，请稍后再试。',
};

export function ExerciseView({ ready, onNotebook }: { ready: boolean; onNotebook: (notebook: NotebookFile) => void }) {
  const active = useRef(false);
  const [text, setText] = useState('');
  const [model, setModel] = useState<ExerciseModel>('ant');
  const [installed, setInstalled] = useState<boolean>();
  const [working, setWorking] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => { active.current = true; return () => { active.current = false; }; }, []);

  useEffect(() => {
    if (!ready) return;
    let current = true;
    void exerciseInstalled().then(value => { if (current) setInstalled(value); }).catch(() => {});
    return () => { current = false; };
  }, [ready]);

  async function submit() {
    if (!text.trim() || working || !ready || installed === false) return;
    setWorking(true);
    setError('');
    try {
      const notebook = await modelExercise(text.trim(), model);
      if (active.current) onNotebook(notebook);
    } catch (reason) {
      if (active.current) {
        const message = reason instanceof Error ? reason.message : '';
        setError(messages[message] || '识别失败，请稍后重试。');
      }
    } finally {
      if (active.current) setWorking(false);
    }
  }

  return <main className="exercise-view" aria-label={t(exerciseTitle)}>
    <form onSubmit={event => { event.preventDefault(); void submit(); }} className="exercise-form">
      <h1>{t(exerciseTitle)}</h1>
      <div className="exercise-settings">
        <label>{t('识别模型')}<select value={model} onChange={event => { setModel(event.target.value as ExerciseModel); setError(''); }} disabled={working}>
          <option value="ant">ant (100M)</option><option value="maggot">maggot (10M)</option>
        </select></label>
        <p>{t('训练集')} · {t('高中数学物理习题')}</p>
      </div>
      <label>{t('题目')}<textarea value={text} onChange={event => { setText(event.target.value); setError(''); }} disabled={working} maxLength={1000}
        placeholder={t('目前暂时只支持纯文字问题识别')} /></label>
      <button className="exercise-submit" type="submit" disabled={!ready || !text.trim() || working || installed === false}>
        {working ? <LoaderCircle className="spin" size={18} /> : <ScanText size={18} />}{t(working ? '正在识别…' : '生成 .cixnb')}
      </button>
      {(error || installed === false) && <p className="exercise-error" role="alert">{t(error || messages.model_unavailable)}</p>}
    </form>
  </main>;
}
