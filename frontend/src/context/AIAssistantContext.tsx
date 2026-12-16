import React, { createContext, useContext, useState, useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import { apiClient } from '../api/client';
import { ConversationMessage, ToolTraceItem } from '../types';

interface AIAssistantContextType {
  isOpen: boolean;
  openSidebar: () => void;
  closeSidebar: () => void;
  toggleSidebar: () => void;
  messages: ConversationMessage[];
  conversationId: string | null;
  loading: boolean;
  activeToolsExecuting: string[];
  sendMessage: (query: string) => Promise<void>;
  clearConversation: () => void;
}

const AIAssistantContext = createContext<AIAssistantContextType | undefined>(undefined);

const STORAGE_KEY_CONV_ID = 'insightflow_ai_conv_id';
const STORAGE_KEY_MSGS = 'insightflow_ai_msgs';

export const AIAssistantProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [isOpen, setIsOpen] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(false);
  const [activeToolsExecuting, setActiveToolsExecuting] = useState<string[]>([]);
  const location = useLocation();

  const [conversationId, setConversationId] = useState<string | null>(() => {
    return sessionStorage.getItem(STORAGE_KEY_CONV_ID) || null;
  });

  const [messages, setMessages] = useState<ConversationMessage[]>(() => {
    try {
      const saved = sessionStorage.getItem(STORAGE_KEY_MSGS);
      if (saved) {
        return JSON.parse(saved);
      }
    } catch (e) {
      console.error('Failed to parse saved conversation messages', e);
    }
    return [
      {
        id: 'welcome',
        role: 'assistant',
        content:
          "Hello! I am your **InsightFlow Cross-Application Intelligence Assistant**. I have verified read access to all business modules: Sales, Inventory, Customers, Products, and Business Reports.\n\nAsk me any cross-module question (e.g. *\"Why did sales decline this month?\"* or *\"Which products have rising demand and low stock?\"*), and I will investigate real database records for you.",
        is_llm_powered: false,
        model_used: 'cross-application-engine',
        created_at: new Date().toISOString()
      }
    ];
  });

  // Save conversation state to sessionStorage
  useEffect(() => {
    if (conversationId) {
      sessionStorage.setItem(STORAGE_KEY_CONV_ID, conversationId);
    }
    sessionStorage.setItem(STORAGE_KEY_MSGS, JSON.stringify(messages));
  }, [conversationId, messages]);

  const openSidebar = () => setIsOpen(true);
  const closeSidebar = () => setIsOpen(false);
  const toggleSidebar = () => setIsOpen((prev) => !prev);

  const sendMessage = async (query: string) => {
    if (!query.trim() || loading) return;

    const userMsg: ConversationMessage = {
      id: `user_${Date.now()}`,
      role: 'user',
      content: query.trim(),
      created_at: new Date().toISOString()
    };

    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);
    setActiveToolsExecuting(['Investigating database...']);

    try {
      const res = await apiClient.agentChat(
        query.trim(),
        conversationId || undefined,
        location.pathname
      );

      if (res.conversation_id) {
        setConversationId(res.conversation_id);
      }

      const actionExecuted = res.action_executed ||
        (res.tool_traces?.some((t: ToolTraceItem) => ['adjust_product_inventory', 'update_product_reorder_threshold', 'update_order_status'].includes(t.tool_name)) ? { action: 'data_mutation' } : null);

      if (actionExecuted) {
        window.dispatchEvent(
          new CustomEvent('insightflow-refresh-data', {
            detail: actionExecuted
          })
        );
      }

      const asstMsg: ConversationMessage = {
        id: res.message_id || `asst_${Date.now()}`,
        role: 'assistant',
        content: res.answer,
        tool_traces: res.tool_traces,
        canvas: res.canvas,
        action_executed: actionExecuted,
        is_llm_powered: res.is_llm_powered,
        model_used: res.model_used,
        created_at: new Date().toISOString()
      };

      setMessages((prev) => [...prev, asstMsg]);
    } catch (err: any) {
      console.error('Agent chat error', err);
      const errMsg: ConversationMessage = {
        id: `err_${Date.now()}`,
        role: 'assistant',
        content: `**Investigation Notice**: Encountered an error executing the inquiry: ${err.message || 'Server error'}. Please try again or rephrase your question.`,
        is_llm_powered: false,
        created_at: new Date().toISOString()
      };
      setMessages((prev) => [...prev, errMsg]);
    } finally {
      setLoading(false);
      setActiveToolsExecuting([]);
    }
  };

  const clearConversation = () => {
    sessionStorage.removeItem(STORAGE_KEY_CONV_ID);
    sessionStorage.removeItem(STORAGE_KEY_MSGS);
    setConversationId(null);
    setMessages([
      {
        id: 'welcome_reset',
        role: 'assistant',
        content:
          "Conversation history cleared. I am ready for your next cross-module inquiry across Sales, Inventory, Customers, and Products.",
        created_at: new Date().toISOString()
      }
    ]);
  };

  return (
    <AIAssistantContext.Provider
      value={{
        isOpen,
        openSidebar,
        closeSidebar,
        toggleSidebar,
        messages,
        conversationId,
        loading,
        activeToolsExecuting,
        sendMessage,
        clearConversation
      }}
    >
      {children}
    </AIAssistantContext.Provider>
  );
};

export const useAIAssistant = () => {
  const ctx = useContext(AIAssistantContext);
  if (!ctx) {
    throw new Error('useAIAssistant must be used within an AIAssistantProvider');
  }
  return ctx;
};
