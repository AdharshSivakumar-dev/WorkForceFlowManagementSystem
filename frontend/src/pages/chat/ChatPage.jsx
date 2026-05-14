import React, { useState, useEffect, useRef } from 'react';
import { Send, User as UserIcon, MessageSquare } from 'lucide-react';
import api from '../../lib/api';
import useAuthStore from '../../store/authStore';
import toast from 'react-hot-toast';
import NewMessageModal from './NewMessageModal';

const ChatPage = () => {
  const [conversations, setConversations] = useState([]);
  const [activeChat, setActiveChat] = useState(null);
  const [messages, setMessages] = useState([]);
  const [newMessage, setNewMessage] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const wsRef = useRef(null);
  const messagesEndRef = useRef(null);
  const activeChatRef = useRef(null);
  const { user, token } = useAuthStore();

  useEffect(() => {
    activeChatRef.current = activeChat;
  }, [activeChat]);

  useEffect(() => {
    fetchConversations();
    
    if (token) {
      // Connect to WebSocket
      const wsUrl = `ws://localhost:8000/api/chat/ws/${token}`;
      wsRef.current = new WebSocket(wsUrl);
      
      wsRef.current.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === 'new_message') {
          const currentActive = activeChatRef.current;
          if (currentActive && String(data.message.conversation_id) === String(currentActive.id)) {
            setMessages(prev => [...prev, data.message]);
            // Mark as read
            wsRef.current.send(JSON.stringify({
              action: 'mark_read',
              conversation_id: currentActive.id
            }));
          } else {
            // Update unread count
            fetchConversations();
          }
        }
      };
      
      return () => {
        if (wsRef.current) wsRef.current.close();
      };
    }
  }, [token]);

  useEffect(() => {
    if (activeChat) {
      fetchMessages(activeChat.id);
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({
          action: 'mark_read',
          conversation_id: activeChat.id
        }));
      }
    }
  }, [activeChat]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const fetchConversations = async () => {
    try {
      const response = await api.get('/api/chat/conversations');
      setConversations(response.data.conversations || []);
    } catch (error) {
      toast.error('Failed to load chats');
    } finally {
      setIsLoading(false);
    }
  };

  const fetchMessages = async (convId) => {
    try {
      const response = await api.get(`/api/chat/conversations/${convId}/messages`);
      setMessages(response.data.messages || []);
      // Update local unread count
      setConversations(prev => prev.map(c => 
        c.id === convId ? { ...c, unread_count: 0 } : c
      ));
    } catch (error) {
      toast.error('Failed to load messages');
    }
  };

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!newMessage.trim() || !activeChat) return;

    const content = newMessage;
    setNewMessage('');

    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        action: 'send_message',
        conversation_id: activeChat.id,
        content: content
      }));
    } else {
      // Fallback to REST
      try {
        const response = await api.post(`/api/chat/conversations/${activeChat.id}/messages`, { content });
        setMessages(prev => [...prev, response.data]);
        fetchConversations();
      } catch (error) {
        toast.error('Failed to send message');
      }
    }
  };

  return (
    <div className="h-[calc(100vh-8rem)] flex gap-6 animate-fade-in">
      {/* Conversations List */}
      <div className="w-1/3 glass-card flex flex-col h-full">
        <div className="p-4 border-b border-slate-200 dark:border-white/10 flex items-center justify-between">
          <h2 className="font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <MessageSquare size={18} className="text-brand-500" /> Messages
          </h2>
          <button onClick={() => setIsModalOpen(true)} className="p-2 bg-brand-50 hover:bg-brand-100 dark:bg-brand-500/10 dark:hover:bg-brand-500/20 text-brand-600 dark:text-brand-400 rounded-lg transition-colors">
            <UserIcon size={18} />
          </button>
        </div>
        
        <div className="flex-1 overflow-y-auto p-2">
          {isLoading ? (
            <div className="flex justify-center p-4"><div className="w-6 h-6 border-2 border-brand-500/30 border-t-brand-500 rounded-full animate-spin"></div></div>
          ) : conversations.length === 0 ? (
            <div className="text-center p-4 text-slate-500 text-sm">No conversations yet</div>
          ) : (
            conversations.map((conv) => (
              <div 
                key={conv.id}
                onClick={() => setActiveChat(conv)}
                className={`p-3 rounded-lg flex items-center gap-3 cursor-pointer transition-colors mb-1 ${
                  activeChat?.id === conv.id 
                    ? 'bg-brand-50 dark:bg-brand-500/10 border border-brand-100 dark:border-brand-500/20' 
                    : 'hover:bg-slate-50 dark:hover:bg-white/5 border border-transparent'
                }`}
              >
                <div className="relative">
                  <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-brand-500 to-accent-500 flex items-center justify-center text-white font-medium">
                    {conv.other_user_name?.charAt(0) || <UserIcon size={18} />}
                  </div>
                  {conv.unread_count > 0 && (
                    <div className="absolute -top-1 -right-1 w-5 h-5 rounded-full bg-red-500 text-white text-xs flex items-center justify-center font-bold border-2 border-white dark:border-dark-bg">
                      {conv.unread_count}
                    </div>
                  )}
                </div>
                <div className="flex-1 min-w-0">
                  <h4 className="font-medium text-sm text-slate-900 dark:text-white truncate">
                    {conv.other_user_name}
                  </h4>
                  <p className="text-xs text-slate-500 truncate">
                    {conv.last_message || 'No messages yet'}
                  </p>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Chat Area */}
      <div className="flex-1 glass-card flex flex-col h-full">
        {activeChat ? (
          <>
            <div className="p-4 border-b border-slate-200 dark:border-white/10 flex items-center gap-3">
              <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-brand-500 to-accent-500 flex items-center justify-center text-white font-medium">
                {activeChat.other_user_name?.charAt(0)}
              </div>
              <div>
                <h3 className="font-bold text-slate-900 dark:text-white">{activeChat.other_user_name}</h3>
              </div>
            </div>
            
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
              {messages.map((msg, i) => {
                const isMe = String(msg.sender_id) === String(user.id);
                return (
                  <div key={msg.id || i} className={`flex ${isMe ? 'justify-end' : 'justify-start'}`}>
                    <div className={`max-w-[70%] rounded-2xl px-4 py-2 text-sm shadow-sm ${
                      isMe 
                        ? 'bg-gradient-to-r from-brand-600 to-brand-500 text-white rounded-br-none' 
                        : 'bg-white dark:bg-white/10 border border-slate-100 dark:border-white/5 text-slate-800 dark:text-slate-200 rounded-bl-none'
                    }`}>
                      {msg.content}
                      <div className={`text-[10px] mt-1 text-right ${isMe ? 'text-brand-100' : 'text-slate-400'}`}>
                        {new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </div>
                    </div>
                  </div>
                );
              })}
              <div ref={messagesEndRef} />
            </div>

            <div className="p-4 border-t border-slate-200 dark:border-white/10 bg-white/50 dark:bg-black/20">
              <form onSubmit={handleSendMessage} className="flex gap-2">
                <input
                  type="text"
                  value={newMessage}
                  onChange={(e) => setNewMessage(e.target.value)}
                  placeholder="Type a message..."
                  className="flex-1 glass-input bg-white/80 dark:bg-black/40"
                />
                <button 
                  type="submit" 
                  disabled={!newMessage.trim()}
                  className="btn-primary flex items-center justify-center p-3 rounded-xl disabled:opacity-50"
                >
                  <Send size={18} />
                </button>
              </form>
            </div>
          </>
        ) : (
          <div className="flex-1 flex flex-col items-center justify-center text-slate-500 dark:text-slate-400">
            <div className="w-16 h-16 rounded-full bg-slate-100 dark:bg-white/5 flex items-center justify-center mb-4">
              <MessageSquare size={32} className="text-slate-400" />
            </div>
            <p>Select a conversation to start messaging</p>
          </div>
        )}
      </div>

      <NewMessageModal 
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        onSelect={(conv) => {
          fetchConversations();
          setActiveChat(conv);
        }}
      />
    </div>
  );
};

export default ChatPage;
