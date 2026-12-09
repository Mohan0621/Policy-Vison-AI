import React, { useState, useEffect, useRef } from 'react';
import {
  ArrowUp, Plus, Copy, Check, BookOpen, ChevronDown, ChevronUp,
  Sparkles, Download, Maximize2, X, RotateCcw, Square
} from 'lucide-react';
import { apiClient, IndianLanguage, QAMessage, VisualStyle } from '../api/client';
import { PromptSuggestionChips } from '../components/qa/PromptSuggestionChips';
import { BrandLogoMark } from '../components/BrandLogo';

interface QAPageProps {
  currentLanguage: IndianLanguage;
  currentStyle: VisualStyle;
}

interface ChatMessage extends QAMessage {
  visualTaskId?: string | null;
  visualUrl?: string | null;
  visualStatus?: 'pending' | 'running' | 'complete' | 'failed';
  isStreaming?: boolean;
  followUpQuestions?: string[];
}

const renderInline = (text: string): React.ReactNode[] => {
  const parts = text.split(/(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g);
  return parts.map((part, i) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return <strong key={i} className="font-semibold text-[#09090B]">{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith('*') && part.endsWith('*') && part.length > 2) {
      return <em key={i} className="italic text-[#3F3F46]">{part.slice(1, -1)}</em>;
    }
    if (part.startsWith('`') && part.endsWith('`')) {
      return (
        <code key={i} className="px-1.5 py-0.5 rounded bg-[#F4F4F5] text-[#09090B] font-mono text-[13px]">
          {part.slice(1, -1)}
        </code>
      );
    }
    return <React.Fragment key={i}>{part}</React.Fragment>;
  });
};

const MarkdownContent: React.FC<{ content: string }> = ({ content }) => {
  const lines = content.split('\n');
  const blocks: React.ReactNode[] = [];
  let listItems: { ordered: boolean; text: string }[] = [];

  const flushList = (keyPrefix: string) => {
    if (listItems.length === 0) return;
    const isOrdered = listItems[0].ordered;
    const Tag = isOrdered ? 'ol' : 'ul';
    blocks.push(
      <Tag
        key={`${keyPrefix}-list`}
        className={`my-2.5 space-y-1.5 pl-5 text-[15px] leading-relaxed text-[#18181B] ${
          isOrdered ? 'list-decimal' : 'list-disc'
        }`}
      >
        {listItems.map((item, idx) => (
          <li key={idx} className="pl-1">{renderInline(item.text)}</li>
        ))}
      </Tag>
    );
    listItems = [];
  };

  lines.forEach((rawLine, idx) => {
    const line = rawLine.trim();
    if (!line) {
      flushList(`b${idx}`);
      return;
    }

    if (line.startsWith('### ')) {
      flushList(`b${idx}`);
      blocks.push(
        <h4 key={idx} className="text-[15px] font-bold text-[#09090B] mt-4 mb-1.5">
          {renderInline(line.slice(4))}
        </h4>
      );
    } else if (line.startsWith('## ') || line.startsWith('# ')) {
      flushList(`b${idx}`);
      blocks.push(
        <h3 key={idx} className="text-base font-bold text-[#09090B] mt-4 mb-2">
          {renderInline(line.replace(/^#{1,3}\s+/, ''))}
        </h3>
      );
    } else if (/^[-*•]\s+/.test(line)) {
      if (listItems.length > 0 && listItems[0].ordered) flushList(`b${idx}`);
      listItems.push({ ordered: false, text: line.replace(/^[-*•]\s+/, '') });
    } else if (/^\d+[.)]\s+/.test(line)) {
      if (listItems.length > 0 && !listItems[0].ordered) flushList(`b${idx}`);
      listItems.push({ ordered: true, text: line.replace(/^\d+[.)]\s+/, '') });
    } else {
      flushList(`b${idx}`);
      blocks.push(
        <p key={idx} className="text-[15px] leading-[1.7] text-[#18181B] my-2 first:mt-0 last:mb-0">
          {renderInline(line)}
        </p>
      );
    }
  });

  flushList('end');
  return <div className="space-y-1">{blocks}</div>;
};

export const QAPage: React.FC<QAPageProps> = ({ currentLanguage, currentStyle }) => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputQuestion, setInputQuestion] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [copiedIdx, setCopiedIdx] = useState<number | null>(null);
  const [openSources, setOpenSources] = useState<Record<number, boolean>>({});
  const [lightboxUrl, setLightboxUrl] = useState<string | null>(null);

  const chatBottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const streamTimerRef = useRef<number | null>(null);

  const fetchHistory = async () => {
    try {
      const res = await apiClient.qa.getHistory();
      if (res.success && res.data) {
        setMessages(res.data.history);
      }
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchHistory();
    return () => {
      if (streamTimerRef.current) window.clearInterval(streamTimerRef.current);
    };
  }, []);

  useEffect(() => {
    chatBottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }, [inputQuestion]);

  const stopStreaming = () => {
    if (streamTimerRef.current) {
      window.clearInterval(streamTimerRef.current);
      streamTimerRef.current = null;
    }
    setIsStreaming(false);
    setMessages((prev) => prev.map((m) => (m.isStreaming ? { ...m, isStreaming: false } : m)));
  };

  const pollInlineVisual = (msgIndex: number, taskId: string) => {
    let attempts = 0;
    const interval = setInterval(async () => {
      attempts++;
      try {
        const res = await apiClient.generate.getTaskStatus(taskId);
        if (res.success && res.data) {
          if (res.data.status === 'complete' && res.data.result?.image_id) {
            clearInterval(interval);
            const url = apiClient.export.getImageUrl(res.data.result.image_id);
            setMessages((prev) =>
              prev.map((m, i) =>
                i === msgIndex ? { ...m, visualStatus: 'complete', visualUrl: url } : m
              )
            );
          } else if (res.data.status === 'failed' || attempts >= 45) {
            clearInterval(interval);
            setMessages((prev) =>
              prev.map((m, i) => (i === msgIndex ? { ...m, visualStatus: 'failed' } : m))
            );
          }
        }
      } catch {
        if (attempts >= 45) clearInterval(interval);
      }
    }, 2000);
  };

  const streamAssistantReply = (
    fullText: string,
    citations: ChatMessage['citations'],
    taskId: string | null,
    followUpQuestions: string[] = []
  ) => {
    if (streamTimerRef.current) window.clearInterval(streamTimerRef.current);
    const words = fullText.split(/(\s+)/);
    let cursor = 0;

    const initialMsg: ChatMessage = {
      role: 'assistant',
      content: '',
      citations,
      timestamp: new Date().toISOString(),
      visualTaskId: taskId,
      visualStatus: taskId ? 'running' : undefined,
      isStreaming: true,
      followUpQuestions,
    };

    let targetIndex = 0;
    setMessages((prev) => {
      targetIndex = prev.length;
      if (taskId) pollInlineVisual(targetIndex, taskId);
      return [...prev, initialMsg];
    });

    setIsStreaming(true);
    streamTimerRef.current = window.setInterval(() => {
      cursor = Math.min(words.length, cursor + 3);
      const chunk = words.slice(0, cursor).join('');
      const done = cursor >= words.length;

      setMessages((prev) =>
        prev.map((m, i) =>
          i === targetIndex ? { ...m, content: chunk, isStreaming: !done } : m
        )
      );

      if (done) {
        if (streamTimerRef.current) {
          window.clearInterval(streamTimerRef.current);
          streamTimerRef.current = null;
        }
        setIsStreaming(false);
      }
    }, 18);
  };

  const handleSend = async (customQ?: string) => {
    const q = (typeof customQ === 'string' ? customQ : inputQuestion).trim();
    if (!q || isLoading || isStreaming) return;

    setInputQuestion('');
    setErrorMsg(null);
    setIsLoading(true);

    const userMsg: ChatMessage = {
      role: 'user',
      content: q,
      citations: [],
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMsg]);

    try {
      const res = await apiClient.qa.ask(q, currentStyle, currentLanguage);
      if (res.success && res.data) {
        streamAssistantReply(
          res.data.answer,
          res.data.citations,
          res.data.visual_task_id,
          res.data.follow_up_questions || []
        );
      } else {
        const errText =
          res.error?.code === 'NO_DOCUMENT'
            ? 'No active policy document was found in this session. Please upload or select a policy in **Policy Ingestion** first, then ask your question.'
            : res.error?.message || 'Failed to get answer.';
        setErrorMsg(res.error?.message || 'Failed to get answer.');
        setMessages((prev) => [
          ...prev,
          {
            role: 'assistant',
            content: errText,
            citations: [],
            timestamp: new Date().toISOString(),
          },
        ]);
      }
    } catch (err: any) {
      const msg = err?.message || 'Could not reach backend.';
      setErrorMsg(msg);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `Connection error: ${msg}`,
          citations: [],
          timestamp: new Date().toISOString(),
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleRegenerate = () => {
    const lastUser = [...messages].reverse().find((m) => m.role === 'user');
    if (lastUser && !isLoading && !isStreaming) {
      handleSend(lastUser.content);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleCopy = (idx: number, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedIdx(idx);
    setTimeout(() => setCopiedIdx(null), 1800);
  };

  const handleClearHistory = async () => {
    stopStreaming();
    try {
      await apiClient.qa.clearHistory();
      setMessages([]);
      setOpenSources({});
      setErrorMsg(null);
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <div className="flex flex-col h-[calc(100vh-3.5rem)] bg-white">
      {/* Slim ChatGPT / Gemini Top Bar */}
      <div className="flex items-center justify-between px-4 sm:px-8 py-3 border-b border-[#F4F4F5] shrink-0">
        <div className="flex items-center gap-2.5">
          <span className="text-sm font-semibold text-[#09090B]">Policy Intelligence</span>
          <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-[#52525B] bg-[#F4F4F5] px-2.5 py-0.5 rounded-full">
            <Sparkles className="w-3 h-3 text-[#1B98F2]" />
            Groq AI · Grounded
          </span>
        </div>
        <button
          onClick={handleClearHistory}
          disabled={messages.length === 0 && !errorMsg}
          className="inline-flex items-center gap-1.5 text-xs font-medium text-[#52525B] hover:text-[#09090B] px-3 py-1.5 rounded-full hover:bg-[#F4F4F5] transition-colors disabled:opacity-40 cursor-pointer"
        >
          <Plus className="w-3.5 h-3.5" />
          <span>New chat</span>
        </button>
      </div>

      {/* Scrollable Conversation Column */}
      <div className="flex-1 overflow-y-auto">
        <div className="max-w-3xl mx-auto px-4 sm:px-6 py-6 space-y-6">
          {messages.length === 0 ? (
            <div className="pt-10 sm:pt-16 pb-6 text-center space-y-6">
              <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-[#000000] text-white shadow-sm mx-auto">
                <BrandLogoMark size={22} variant="light" />
              </div>
              <div className="space-y-1.5">
                <h2 className="text-2xl sm:text-3xl font-semibold text-[#09090B] tracking-tight">
                  Ask anything about your policy
                </h2>
                <p className="text-sm text-[#71717A] max-w-md mx-auto">
                  Grounded answers with exact clause citations and instant visual explainers.
                </p>
              </div>
              <div className="text-left">
                <PromptSuggestionChips
                  onSelectPrompt={(promptText) => handleSend(promptText)}
                  isLoading={isLoading}
                />
              </div>
            </div>
          ) : (
            messages.map((m, idx) => {
              const isLastAssistant =
                m.role === 'assistant' && idx === messages.length - 1;
              return (
                <div key={idx} className="group">
                  {m.role === 'user' ? (
                    <div className="flex justify-end">
                      <div className="max-w-[82%] bg-[#F4F4F5] text-[#09090B] rounded-3xl px-5 py-3 text-[15px] leading-relaxed whitespace-pre-wrap">
                        {m.content}
                      </div>
                    </div>
                  ) : (
                    <div className="flex items-start gap-3.5">
                      <div className="w-7 h-7 rounded-full bg-[#000000] text-white flex items-center justify-center shrink-0 mt-0.5 shadow-2xs">
                        <BrandLogoMark size={13} variant="light" />
                      </div>
                      <div className="flex-1 min-w-0 space-y-3">
                        <div>
                          <MarkdownContent content={m.content} />
                          {m.isStreaming && (
                            <span className="inline-block w-2 h-4 bg-[#1B98F2] ml-1 align-middle animate-pulse rounded-xs" />
                          )}
                        </div>

                        {/* Inline AI Visual Generation */}
                        {m.visualStatus === 'running' && (
                          <div className="inline-flex items-center gap-2 px-3.5 py-2 rounded-2xl bg-[#F8FAFC] border border-[#E2E8F0] text-xs text-[#52525B]">
                            <span className="w-2 h-2 rounded-full bg-[#1B98F2] animate-pulse" />
                            <span>Generating FLUX.2 visual explainer...</span>
                          </div>
                        )}
                        {m.visualStatus === 'complete' && m.visualUrl && (
                          <div className="max-w-sm rounded-2xl overflow-hidden border border-[#E4E4E7] shadow-sm bg-white">
                            <img
                              src={m.visualUrl}
                              alt="Generated policy visual"
                              onClick={() => setLightboxUrl(m.visualUrl!)}
                              className="w-full h-auto object-cover cursor-pointer hover:opacity-95 transition-opacity"
                            />
                            <div className="flex items-center justify-between px-3 py-2 bg-[#FAFAFA] border-t border-[#E4E4E7] text-[11px] text-[#52525B]">
                              <span>1024×1024 · 150 DPI Visual</span>
                              <div className="flex items-center gap-2">
                                <button
                                  onClick={() => setLightboxUrl(m.visualUrl!)}
                                  className="hover:text-[#09090B] cursor-pointer"
                                  title="Expand"
                                >
                                  <Maximize2 className="w-3.5 h-3.5" />
                                </button>
                                <a
                                  href={m.visualUrl}
                                  download="policy_visual.png"
                                  className="hover:text-[#09090B]"
                                  title="Download PNG"
                                >
                                  <Download className="w-3.5 h-3.5" />
                                </a>
                              </div>
                            </div>
                          </div>
                        )}

                        {/* Action Bar: Copy + Regenerate + Collapsible Sources */}
                        {!m.isStreaming && (
                          <div className="flex flex-wrap items-center gap-2 pt-1">
                            <button
                              onClick={() => handleCopy(idx, m.content)}
                              className="inline-flex items-center gap-1.5 text-xs text-[#71717A] hover:text-[#09090B] px-2.5 py-1 rounded-full hover:bg-[#F4F4F5] transition-colors cursor-pointer"
                            >
                              {copiedIdx === idx ? (
                                <>
                                  <Check className="w-3.5 h-3.5 text-[#158142]" />
                                  <span className="text-[#158142] font-medium">Copied</span>
                                </>
                              ) : (
                                <>
                                  <Copy className="w-3.5 h-3.5" />
                                  <span>Copy</span>
                                </>
                              )}
                            </button>

                            {isLastAssistant && (
                              <button
                                onClick={handleRegenerate}
                                disabled={isLoading || isStreaming}
                                className="inline-flex items-center gap-1.5 text-xs text-[#71717A] hover:text-[#09090B] px-2.5 py-1 rounded-full hover:bg-[#F4F4F5] transition-colors cursor-pointer"
                              >
                                <RotateCcw className="w-3.5 h-3.5" />
                                <span>Regenerate</span>
                              </button>
                            )}

                            {m.citations && m.citations.length > 0 && (
                              <button
                                onClick={() =>
                                  setOpenSources((prev) => ({ ...prev, [idx]: !prev[idx] }))
                                }
                                className="inline-flex items-center gap-1.5 text-xs font-medium text-[#52525B] hover:text-[#09090B] bg-[#F4F4F5] hover:bg-[#E4E4E7] px-3 py-1 rounded-full transition-colors cursor-pointer"
                              >
                                <BookOpen className="w-3 h-3 text-[#1B98F2]" />
                                <span>Sources ({m.citations.length})</span>
                                {openSources[idx] ? (
                                  <ChevronUp className="w-3 h-3" />
                                ) : (
                                  <ChevronDown className="w-3 h-3" />
                                )}
                              </button>
                            )}
                          </div>
                        )}

                        {openSources[idx] && m.citations && m.citations.length > 0 && (
                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1">
                            {m.citations.map((c, ci) => (
                              <div
                                key={ci}
                                className="p-3 rounded-xl bg-[#FAFAFA] border border-[#E4E4E7] text-xs space-y-1"
                              >
                                <div className="font-semibold text-[#09090B] flex items-center justify-between gap-2">
                                  <span className="truncate">{c.section_heading}</span>
                                  <span className="text-[10px] text-[#1B98F2] shrink-0">
                                    p.{c.page_number} · {(c.relevance_score * 100).toFixed(0)}%
                                  </span>
                                </div>
                                <p className="text-[#71717A] line-clamp-2 italic">
                                  "{c.passage_text}"
                                </p>
                              </div>
                            ))}
                          </div>
                        )}

                        {/* Interactive LLM-Generated Follow-Up Pills after last reply */}
                        {isLastAssistant && !m.isStreaming && !isLoading && m.followUpQuestions && m.followUpQuestions.length > 0 && (
                          <div className="flex flex-wrap gap-2 pt-2">
                            {m.followUpQuestions.map((chip, ci) => (
                              <button
                                key={ci}
                                onClick={() => handleSend(chip)}
                                className="text-xs text-[#3F3F46] hover:text-[#09090B] bg-[#F8FAFC] hover:bg-[#EFF6FF] border border-[#E2E8F0] hover:border-[#1B98F2]/40 px-3 py-1.5 rounded-full transition-colors cursor-pointer"
                              >
                                {chip}
                              </button>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              );
            })
          )}

          {isLoading && (
            <div className="flex items-start gap-3.5">
              <div className="w-7 h-7 rounded-full bg-[#000000] text-white flex items-center justify-center shrink-0">
                <BrandLogoMark size={13} variant="light" />
              </div>
              <div className="flex items-center gap-2 py-2 text-sm text-[#71717A]">
                <span className="flex gap-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-[#71717A] animate-bounce [animation-delay:-0.3s]" />
                  <span className="w-1.5 h-1.5 rounded-full bg-[#71717A] animate-bounce [animation-delay:-0.15s]" />
                  <span className="w-1.5 h-1.5 rounded-full bg-[#71717A] animate-bounce" />
                </span>
                <span className="text-xs">Analyzing policy clauses...</span>
              </div>
            </div>
          )}

          <div ref={chatBottomRef} />
        </div>
      </div>

      {/* ChatGPT / Gemini Floating Prompt Composer */}
      <div className="shrink-0 px-4 sm:px-6 pb-4 pt-2 bg-gradient-to-t from-white via-white to-transparent">
        <div className="max-w-3xl mx-auto">
          {errorMsg && (
            <div className="mb-2 px-3.5 py-2 bg-rose-50 text-rose-700 text-xs rounded-xl border border-rose-200 flex items-center justify-between">
              <span>{errorMsg}</span>
              <button onClick={() => setErrorMsg(null)} className="ml-2 text-rose-500 hover:text-rose-700 cursor-pointer">
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          )}
          <div className="relative flex items-end bg-[#F4F4F5] border border-[#E4E4E7] focus-within:bg-white focus-within:border-[#1B98F2] focus-within:shadow-sm rounded-[26px] px-4 py-2.5 transition-all">
            <textarea
              ref={textareaRef}
              rows={1}
              value={inputQuestion}
              onChange={(e) => setInputQuestion(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Message PolicyVision..."
              disabled={isLoading}
              className="flex-1 bg-transparent resize-none border-0 focus:outline-none text-[15px] text-[#09090B] placeholder:text-[#71717A] max-h-40 py-1 pr-3 leading-relaxed"
            />
            {isStreaming ? (
              <button
                type="button"
                onClick={stopStreaming}
                className="w-8 h-8 rounded-full bg-[#000000] text-white flex items-center justify-center shrink-0 hover:bg-[#27272A] transition-all cursor-pointer"
                title="Stop generating"
              >
                <Square className="w-3.5 h-3.5 fill-white" />
              </button>
            ) : (
              <button
                type="button"
                onClick={() => handleSend()}
                disabled={isLoading || !inputQuestion.trim()}
                className="w-8 h-8 rounded-full bg-[#000000] text-white flex items-center justify-center shrink-0 hover:bg-[#27272A] disabled:opacity-25 disabled:pointer-events-none transition-all cursor-pointer"
                title="Send message"
              >
                <ArrowUp className="w-4 h-4" />
              </button>
            )}
          </div>
          <p className="text-[11px] text-center text-[#A1A1AA] mt-2">
            Answers are grounded in your uploaded policy document. Verify critical limits with your insurer.
          </p>
        </div>
      </div>

      {/* Lightbox Modal for Inline Visuals */}
      {lightboxUrl && (
        <div
          onClick={() => setLightboxUrl(null)}
          className="fixed inset-0 z-50 bg-black/80 backdrop-blur-xs flex items-center justify-center p-4"
        >
          <button
            onClick={() => setLightboxUrl(null)}
            className="absolute top-4 right-4 p-2 rounded-full bg-white/10 text-white hover:bg-white/20 cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
          <img
            src={lightboxUrl}
            alt="Expanded visual"
            onClick={(e) => e.stopPropagation()}
            className="max-w-full max-h-[90vh] rounded-2xl shadow-2xl"
          />
        </div>
      )}
    </div>
  );
};
