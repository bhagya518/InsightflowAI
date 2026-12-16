import React, { useState, useRef, useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import {
  X,
  Send,
  Sparkles,
  Bot,
  RotateCcw,
  Wrench,
  ChevronDown,
  ChevronUp,
  Loader2,
  CheckCircle2,
  AlertTriangle,
  Compass,
  ArrowRight
} from 'lucide-react';
import { useAIAssistant } from '../context/AIAssistantContext';
import { CanvasRenderer } from '../features/ai-analyst/CanvasRenderer';
import { ToolTraceItem } from '../types';

const QUICK_PROMPTS = [
  "Why did sales decline this month?",
  "Find products with increasing demand and low stock.",
  "Which regions have the strongest revenue growth?",
  "Which category contributed the most to sales?",
  "Compare customer purchases this month with last month."
];

export const AIAssistantSidebar: React.FC = () => {
  const {
    isOpen,
    closeSidebar,
    messages,
    loading,
    activeToolsExecuting,
    sendMessage,
    clearConversation
  } = useAIAssistant();

  const [input, setInput] = useState<string>('');
  const [expandedTraces, setExpandedTraces] = useState<Record<string, boolean>>({});
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const location = useLocation();

  // Handle Escape key to close
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) {
        closeSidebar();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, closeSidebar]);

  // Auto-scroll to bottom of messages
  useEffect(() => {
    if (isOpen) {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, loading, isOpen]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;
    sendMessage(input.trim());
    setInput('');
  };

  const toggleTraces = (msgId: string) => {
    setExpandedTraces((prev) => ({
      ...prev,
      [msgId]: !prev[msgId]
    }));
  };

  if (!isOpen) return null;

  return (
    <>
      {/* Backdrop for smaller screens */}
      <div
        className="fixed inset-0 z-40 bg-slate-900/30 backdrop-blur-2xs lg:hidden"
        onClick={closeSidebar}
      />

      <aside className="fixed top-0 bottom-0 right-0 z-50 w-full sm:w-[480px] lg:w-[520px] bg-white border-l border-slate-200/90 shadow-2xl flex flex-col animate-in slide-in-from-right duration-200">
        {/* Header */}
        <div className="h-16 px-5 border-b border-slate-100 flex items-center justify-between bg-slate-50/70">
          <div className="flex items-center space-x-2.5">
            <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-blue-600 to-indigo-600 flex items-center justify-center text-white shadow-xs">
              <Sparkles className="w-4 h-4 text-white" />
            </div>
            <div>
              <div className="text-sm font-bold text-slate-900 tracking-tight flex items-center">
                InsightFlow Assistant
                <span className="ml-2 text-[10px] uppercase font-semibold px-1.5 py-0.2 rounded bg-blue-100 text-blue-700">
                  Cross-App
                </span>
              </div>
              <div className="text-[11px] text-slate-500 font-medium">
                Live access to all 6 application modules
              </div>
            </div>
          </div>

          <div className="flex items-center space-x-1">
            <button
              onClick={clearConversation}
              className="p-1.5 text-slate-400 hover:text-slate-600 hover:bg-slate-200/60 rounded-lg transition-colors cursor-pointer"
              title="Clear Conversation History"
            >
              <RotateCcw className="w-4 h-4" />
            </button>
            <button
              onClick={closeSidebar}
              className="p-1.5 text-slate-400 hover:text-slate-600 hover:bg-slate-200/60 rounded-lg transition-colors cursor-pointer"
              title="Close Assistant (Esc)"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Current Context Pill */}
        <div className="px-5 py-2 bg-blue-50/50 border-b border-blue-100/60 text-[11px] text-blue-900 flex items-center justify-between">
          <div className="flex items-center space-x-1.5 truncate">
            <Compass className="w-3.5 h-3.5 text-blue-600 shrink-0" />
            <span className="text-slate-500">Active View:</span>
            <span className="font-semibold text-blue-800 uppercase tracking-wide">
              {location.pathname.replace('/', '') || 'dashboard'}
            </span>
          </div>
          <span className="text-[10px] text-blue-600 font-medium">Unrestricted data scope</span>
        </div>

        {/* Messages List */}
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex flex-col ${
                msg.role === 'user' ? 'items-end' : 'items-start'
              }`}
            >
              {/* Message Header Label */}
              <div className="text-[10px] text-slate-400 font-semibold uppercase tracking-wider mb-1 px-1 flex items-center space-x-1.5">
                {msg.role === 'user' ? (
                  <span>You</span>
                ) : (
                  <>
                    <Bot className="w-3 h-3 text-blue-600" />
                    <span>Intelligence Analyst</span>
                    {msg.is_llm_powered ? (
                      <span className="text-[9px] font-bold text-indigo-700 bg-indigo-50 px-1.5 py-0.5 rounded border border-indigo-200">
                        {msg.model_used || 'Gemini 2.5 Flash'}
                      </span>
                    ) : (
                      <span className="text-[9px] font-bold text-emerald-700 bg-emerald-50 px-1.5 py-0.5 rounded border border-emerald-200">
                        Verified Deterministic Engine
                      </span>
                    )}
                  </>
                )}
              </div>

              {/* Message Bubble */}
              <div
                className={`rounded-2xl text-xs p-4 leading-relaxed max-w-full ${
                  msg.role === 'user'
                    ? 'bg-blue-600 text-white rounded-br-xs'
                    : 'bg-slate-50 border border-slate-200/80 text-slate-800 rounded-bl-xs shadow-2xs space-y-3'
                }`}
              >
                {/* Action Execution Confirmed Banner */}
                {msg.action_executed && (
                  <div className="flex items-center space-x-2 px-3 py-2 bg-emerald-50 border border-emerald-200 rounded-xl text-[11px] text-emerald-800 font-medium">
                    <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                    <span>Database Mutation Applied & Synchronized Across Pages</span>
                  </div>
                )}

                {/* Formatted Text Content */}
                <div className="whitespace-pre-wrap space-y-2">
                  {msg.content.split('\n\n').map((paragraph, pIdx) => (
                    <p key={pIdx}>
                      {paragraph.split('**').map((part, i) =>
                        i % 2 === 1 ? <strong key={i}>{part}</strong> : part
                      )}
                    </p>
                  ))}
                </div>

                {/* Tool Execution Drawer */}
                {msg.tool_traces && msg.tool_traces.length > 0 && (
                  <div className="pt-2 border-t border-slate-200/70">
                    <button
                      onClick={() => toggleTraces(msg.id)}
                      className="flex items-center justify-between w-full text-[11px] font-semibold text-slate-600 hover:text-slate-900 p-1 rounded hover:bg-slate-100/70 transition-colors cursor-pointer"
                    >
                      <span className="flex items-center space-x-1.5">
                        <Wrench className="w-3 h-3 text-blue-600" />
                        <span>Executed {msg.tool_traces.length} Cross-Module Tools</span>
                      </span>
                      {expandedTraces[msg.id] ? (
                        <ChevronUp className="w-3.5 h-3.5 text-slate-400" />
                      ) : (
                        <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
                      )}
                    </button>

                    {expandedTraces[msg.id] && (
                      <div className="mt-2 space-y-1.5 pl-1">
                        {msg.tool_traces.map((trace: ToolTraceItem, tIdx: number) => (
                          <div
                            key={tIdx}
                            className="p-2 rounded-md bg-white border border-slate-200 text-[10px] space-y-0.5"
                          >
                            <div className="flex items-center justify-between">
                              <span className="font-mono font-bold text-blue-700">
                                {trace.tool_name}()
                              </span>
                              <span className="text-slate-400">{trace.duration_ms}ms</span>
                            </div>
                            {trace.result_summary && (
                              <div className="text-slate-500 truncate">
                                {trace.result_summary}
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* Embedded Dynamic Canvas */}
                {msg.canvas && (
                  <div className="pt-3 border-t border-slate-200">
                    <div className="text-[11px] font-bold text-slate-900 mb-2 uppercase tracking-wider flex items-center">
                      <Sparkles className="w-3.5 h-3.5 text-blue-600 mr-1" /> Dynamic Analysis Canvas
                    </div>
                    <div className="bg-white p-3.5 rounded-xl border border-slate-200 shadow-2xs">
                      <CanvasRenderer canvas={msg.canvas} />
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))}

          {/* Loading Indicator with Live Tools Animation */}
          {loading && (
            <div className="flex flex-col items-start space-y-1.5">
              <div className="text-[10px] text-slate-400 font-semibold uppercase tracking-wider px-1 flex items-center space-x-1">
                <Bot className="w-3 h-3 text-blue-600" />
                <span>Investigating Live Database</span>
              </div>
              <div className="bg-slate-50 border border-slate-200 rounded-2xl p-4 text-xs text-slate-600 flex items-center space-x-3 shadow-2xs">
                <Loader2 className="w-4 h-4 text-blue-600 animate-spin shrink-0" />
                <div className="space-y-0.5">
                  <div className="font-medium text-slate-900">Querying across modules...</div>
                  <div className="text-[11px] text-slate-500">
                    Checking sales momentum, inventory levels, and product economics.
                  </div>
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Suggested Quick Prompts */}
        <div className="px-5 py-2.5 border-t border-slate-100 bg-slate-50/50">
          <div className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider mb-1.5">
            Suggested Inquiries
          </div>
          <div className="flex overflow-x-auto space-x-1.5 pb-1 scrollbar-none">
            {QUICK_PROMPTS.map((prompt, idx) => (
              <button
                key={idx}
                onClick={() => sendMessage(prompt)}
                disabled={loading}
                className="shrink-0 px-2.5 py-1 bg-white hover:bg-blue-50 border border-slate-200 hover:border-blue-300 rounded-full text-[11px] text-slate-700 hover:text-blue-700 transition-colors disabled:opacity-50 cursor-pointer"
              >
                {prompt}
              </button>
            ))}
          </div>
        </div>

        {/* Message Input Box */}
        <div className="p-4 border-t border-slate-200 bg-white">
          <form onSubmit={handleSubmit} className="relative flex items-center">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask anything across Sales, Inventory, Customers, or Products..."
              disabled={loading}
              className="w-full pl-3.5 pr-11 py-2.5 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 disabled:opacity-50"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="absolute right-1.5 p-1.5 bg-blue-600 hover:bg-blue-700 disabled:bg-slate-300 text-white rounded-lg transition-colors cursor-pointer shadow-2xs"
            >
              <Send className="w-3.5 h-3.5" />
            </button>
          </form>
          <div className="text-[10px] text-slate-400 mt-1.5 flex items-center justify-between px-1">
            <span>Enter to send inquiry</span>
            <span>Esc to close</span>
          </div>
        </div>
      </aside>
    </>
  );
};
