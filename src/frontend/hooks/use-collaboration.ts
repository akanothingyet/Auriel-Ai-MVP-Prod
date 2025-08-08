/**
 * useCollaboration - React hook for managing real-time collaboration
 * Provides state management and real-time updates for team collaboration features
 */

import { useEffect, useState, useCallback, useRef } from 'react';
import { 
  CollaborationService, 
  CollaborationUser, 
  VideoAnnotation, 
  TrainingNotification, 
  CollaborationSession,
  TeamActivity,
  CursorPosition,
  createCollaborationService,
  getCollaborationService
} from '@/auriel-ai-platform/src/services/CollaborationService';

interface UseCollaborationConfig {
  websocketUrl?: string;
  authToken: string;
  userId: string;
  userName: string;
  userRole: 'trainer' | 'reviewer' | 'admin' | 'analyst';
  userAvatar?: string;
  autoConnect?: boolean;
  reconnectAttempts?: number;
  heartbeatInterval?: number;
}

interface CollaborationState {
  isConnected: boolean;
  isConnecting: boolean;
  connectionError: string | null;
  currentUser: CollaborationUser | null;
  onlineUsers: CollaborationUser[];
  cursors: Map<string, CursorPosition>;
  typingUsers: Set<string>;
  activeAnnotations: Map<string, VideoAnnotation>;
  activeSessions: CollaborationSession[];
  notifications: TrainingNotification[];
  teamActivities: TeamActivity[];
  connectionStats: {
    reconnectAttempts: number;
    onlineUsersCount: number;
    activeSessionsCount: number;
    unreadNotificationsCount: number;
  };
}

export interface UseCollaborationReturn {
  // State
  state: CollaborationState;
  
  // Connection management
  connect: () => void;
  disconnect: () => void;
  reconnect: () => void;
  
  // User management
  updateStatus: (status: CollaborationUser['status']) => void;
  setCurrentVideo: (videoId: string, currentTime?: number) => void;
  
  // Real-time interaction
  updateCursor: (x: number, y: number, context?: string) => void;
  setTyping: (isTyping: boolean, context?: string) => void;
  syncVideoTime: (videoId: string, currentTime: number) => void;
  
  // Annotations
  addAnnotation: (annotation: Omit<VideoAnnotation, 'id' | 'createdAt'>) => void;
  updateAnnotation: (annotationId: string, updates: Partial<VideoAnnotation>) => void;
  resolveAnnotation: (annotationId: string) => void;
  getVideoAnnotations: (videoId: string) => VideoAnnotation[];
  
  // Training sessions
  createTrainingSession: (session: Omit<CollaborationSession, 'id' | 'createdAt' | 'participants'>) => void;
  joinTrainingSession: (sessionId: string) => void;
  leaveTrainingSession: (sessionId: string) => void;
  
  // Notifications
  sendNotification: (notification: Omit<TrainingNotification, 'id' | 'createdAt'>) => void;
  markNotificationRead: (notificationId: string) => void;
  getUnreadNotifications: () => TrainingNotification[];
  
  // Model training
  startModelTraining: (sessionId: string, modelConfig: any) => void;
  pauseModelTraining: (sessionId: string) => void;
  
  // Clip management
  approveClip: (clipId: string, videoId: string) => void;
  rejectClip: (clipId: string, videoId: string, reason?: string) => void;
  
  // Communication
  sendMessage: (message: string, context: string, mentions?: string[]) => void;
  sendVoiceComment: (audioBlob: Blob, context: string, duration: number) => void;
  
  // Utility functions
  isUserOnline: (userId: string) => boolean;
  getUserById: (userId: string) => CollaborationUser | undefined;
  getConnectionHealth: () => boolean;
}

const DEFAULT_CONFIG = {
  websocketUrl: process.env.NEXT_PUBLIC_WEBSOCKET_URL || 'ws://localhost:3004',
  autoConnect: true,
  reconnectAttempts: 5,
  heartbeatInterval: 30000 // 30 seconds
};

export function useCollaboration(config: UseCollaborationConfig): UseCollaborationReturn {
  const serviceRef = useRef<CollaborationService | null>(null);
  const configRef = useRef(config);
  const [state, setState] = useState<CollaborationState>({
    isConnected: false,
    isConnecting: false,
    connectionError: null,
    currentUser: null,
    onlineUsers: [],
    cursors: new Map(),
    typingUsers: new Set(),
    activeAnnotations: new Map(),
    activeSessions: [],
    notifications: [],
    teamActivities: [],
    connectionStats: {
      reconnectAttempts: 0,
      onlineUsersCount: 0,
      activeSessionsCount: 0,
      unreadNotificationsCount: 0
    }
  });

  // Update config ref when config changes
  useEffect(() => {
    configRef.current = config;
  }, [config]);

  // Initialize collaboration service
  const initializeService = useCallback(() => {
    if (serviceRef.current) {
      serviceRef.current.disconnect();
    }

    const fullConfig = { ...DEFAULT_CONFIG, ...configRef.current };
    serviceRef.current = createCollaborationService({
      websocketUrl: fullConfig.websocketUrl,
      authToken: fullConfig.authToken,
      userId: fullConfig.userId,
      reconnectAttempts: fullConfig.reconnectAttempts,
      heartbeatInterval: fullConfig.heartbeatInterval
    });

    setupEventListeners();
  }, []);

  // Setup event listeners
  const setupEventListeners = useCallback(() => {
    const service = serviceRef.current;
    if (!service) return;

    // Connection events
    service.on('connected', () => {
      setState(prev => ({
        ...prev,
        isConnected: true,
        isConnecting: false,
        connectionError: null,
        currentUser: {
          id: configRef.current.userId,
          name: configRef.current.userName,
          role: configRef.current.userRole,
          avatar: configRef.current.userAvatar,
          color: generateUserColor(configRef.current.userId),
          isOnline: true,
          status: 'available'
        }
      }));
    });

    service.on('disconnected', (reason: string) => {
      setState(prev => ({
        ...prev,
        isConnected: false,
        isConnecting: false,
        connectionError: reason
      }));
    });

    service.on('connection_error', (error: Error) => {
      setState(prev => ({
        ...prev,
        isConnected: false,
        isConnecting: false,
        connectionError: error.message
      }));
    });

    // User presence events
    service.on('user_joined', (user: CollaborationUser) => {
      setState(prev => ({
        ...prev,
        onlineUsers: [...prev.onlineUsers.filter(u => u.id !== user.id), user],
        connectionStats: {
          ...prev.connectionStats,
          onlineUsersCount: prev.onlineUsers.length + 1
        }
      }));
    });

    service.on('user_left', (data: { userId: string; user?: CollaborationUser }) => {
      setState(prev => ({
        ...prev,
        onlineUsers: prev.onlineUsers.filter(u => u.id !== data.userId),
        cursors: new Map([...prev.cursors].filter(([id]) => id !== data.userId)),
        typingUsers: new Set([...prev.typingUsers].filter(id => id !== data.userId)),
        connectionStats: {
          ...prev.connectionStats,
          onlineUsersCount: Math.max(0, prev.connectionStats.onlineUsersCount - 1)
        }
      }));
    });

    service.on('user_status_changed', (data: { userId: string; status: CollaborationUser['status'] }) => {
      setState(prev => ({
        ...prev,
        onlineUsers: prev.onlineUsers.map(user =>
          user.id === data.userId ? { ...user, status: data.status } : user
        )
      }));
    });

    // Cursor tracking events
    service.on('cursor_moved', (cursorData: CursorPosition) => {
      setState(prev => {
        const newCursors = new Map(prev.cursors);
        newCursors.set(cursorData.userId, cursorData);
        return { ...prev, cursors: newCursors };
      });
    });

    service.on('user_typing', (data: { userId: string; isTyping: boolean; context?: string }) => {
      setState(prev => {
        const newTypingUsers = new Set(prev.typingUsers);
        if (data.isTyping) {
          newTypingUsers.add(data.userId);
        } else {
          newTypingUsers.delete(data.userId);
        }
        return { ...prev, typingUsers: newTypingUsers };
      });
    });

    // Video collaboration events
    service.on('video_time_sync', (data: { userId: string; videoId: string; currentTime: number }) => {
      setState(prev => ({
        ...prev,
        onlineUsers: prev.onlineUsers.map(user =>
          user.id === data.userId 
            ? { ...user, currentVideoId: data.videoId, currentTime: data.currentTime }
            : user
        )
      }));
    });

    service.on('annotation_added', (annotation: VideoAnnotation) => {
      setState(prev => {
        const newAnnotations = new Map(prev.activeAnnotations);
        newAnnotations.set(annotation.id, annotation);
        return { ...prev, activeAnnotations: newAnnotations };
      });
    });

    service.on('annotation_updated', (annotation: VideoAnnotation) => {
      setState(prev => {
        const newAnnotations = new Map(prev.activeAnnotations);
        newAnnotations.set(annotation.id, annotation);
        return { ...prev, activeAnnotations: newAnnotations };
      });
    });

    service.on('annotation_resolved', (annotation: VideoAnnotation) => {
      setState(prev => {
        const newAnnotations = new Map(prev.activeAnnotations);
        newAnnotations.set(annotation.id, { ...annotation, resolved: true });
        return { ...prev, activeAnnotations: newAnnotations };
      });
    });

    // Training session events
    service.on('training_session_started', (session: CollaborationSession) => {
      setState(prev => ({
        ...prev,
        activeSessions: [...prev.activeSessions.filter(s => s.id !== session.id), session],
        connectionStats: {
          ...prev.connectionStats,
          activeSessionsCount: prev.connectionStats.activeSessionsCount + 1
        }
      }));
    });

    service.on('training_session_ended', (session: CollaborationSession) => {
      setState(prev => ({
        ...prev,
        activeSessions: prev.activeSessions.map(s =>
          s.id === session.id ? { ...s, isActive: false } : s
        ),
        connectionStats: {
          ...prev.connectionStats,
          activeSessionsCount: Math.max(0, prev.connectionStats.activeSessionsCount - 1)
        }
      }));
    });

    // Notification events
    service.on('notification_received', (notification: TrainingNotification) => {
      setState(prev => ({
        ...prev,
        notifications: [notification, ...prev.notifications.slice(0, 99)], // Keep only 100 notifications
        connectionStats: {
          ...prev.connectionStats,
          unreadNotificationsCount: prev.connectionStats.unreadNotificationsCount + 1
        }
      }));
    });

    // Model training events
    service.on('model_training_progress', (data: { sessionId: string; progress: number; metrics: any }) => {
      // Handle model training progress updates
      console.log('Model training progress:', data);
    });

    service.on('model_ready_for_review', (data: { modelId: string; modelName: string; assignedReviewers: string[] }) => {
      // Handle model ready for review
      console.log('Model ready for review:', data);
    });

    // Clip approval events
    service.on('clip_approved', (data: { clipId: string; approvedBy: string; videoId: string }) => {
      // Handle clip approval
      console.log('Clip approved:', data);
    });

    // State synchronization
    service.on('state_synced', (initialState: any) => {
      setState(prev => ({
        ...prev,
        onlineUsers: initialState.onlineUsers || [],
        activeAnnotations: new Map(initialState.activeAnnotations?.map((a: VideoAnnotation) => [a.id, a]) || []),
        activeSessions: initialState.activeSessions || [],
        notifications: initialState.recentNotifications || [],
        connectionStats: {
          ...prev.connectionStats,
          onlineUsersCount: initialState.onlineUsers?.length || 0,
          activeSessionsCount: initialState.activeSessions?.filter((s: CollaborationSession) => s.isActive).length || 0,
          unreadNotificationsCount: initialState.recentNotifications?.filter((n: TrainingNotification) => !n.metadata?.read).length || 0
        }
      }));
    });
  }, []);

  // Connection management
  const connect = useCallback(() => {
    setState(prev => ({ ...prev, isConnecting: true, connectionError: null }));
    initializeService();
  }, [initializeService]);

  const disconnect = useCallback(() => {
    if (serviceRef.current) {
      serviceRef.current.disconnect();
      serviceRef.current = null;
    }
    setState(prev => ({
      ...prev,
      isConnected: false,
      isConnecting: false,
      onlineUsers: [],
      cursors: new Map(),
      typingUsers: new Set(),
      activeAnnotations: new Map(),
      activeSessions: [],
      connectionStats: {
        reconnectAttempts: 0,
        onlineUsersCount: 0,
        activeSessionsCount: 0,
        unreadNotificationsCount: 0
      }
    }));
  }, []);

  const reconnect = useCallback(() => {
    disconnect();
    setTimeout(connect, 1000);
  }, [connect, disconnect]);

  // Auto-connect on mount
  useEffect(() => {
    if (config.autoConnect !== false) {
      connect();
    }

    return () => {
      disconnect();
    };
  }, []);

  // Service method wrappers
  const updateStatus = useCallback((status: CollaborationUser['status']) => {
    serviceRef.current?.updateUserStatus(status);
  }, []);

  const setCurrentVideo = useCallback((videoId: string, currentTime?: number) => {
    serviceRef.current?.setCurrentVideo(videoId, currentTime);
  }, []);

  const updateCursor = useCallback((x: number, y: number, context?: string) => {
    serviceRef.current?.updateCursorPosition(x, y, context);
  }, []);

  const setTyping = useCallback((isTyping: boolean, context?: string) => {
    serviceRef.current?.setTyping(isTyping, context);
  }, []);

  const syncVideoTime = useCallback((videoId: string, currentTime: number) => {
    serviceRef.current?.syncVideoTime(videoId, currentTime);
  }, []);

  const addAnnotation = useCallback((annotation: Omit<VideoAnnotation, 'id' | 'createdAt'>) => {
    serviceRef.current?.addAnnotation(annotation);
  }, []);

  const updateAnnotation = useCallback((annotationId: string, updates: Partial<VideoAnnotation>) => {
    serviceRef.current?.updateAnnotation(annotationId, updates);
  }, []);

  const resolveAnnotation = useCallback((annotationId: string) => {
    serviceRef.current?.resolveAnnotation(annotationId);
  }, []);

  const getVideoAnnotations = useCallback((videoId: string) => {
    return Array.from(state.activeAnnotations.values()).filter(a => a.videoId === videoId);
  }, [state.activeAnnotations]);

  const createTrainingSession = useCallback((session: Omit<CollaborationSession, 'id' | 'createdAt' | 'participants'>) => {
    serviceRef.current?.createTrainingSession(session);
  }, []);

  const joinTrainingSession = useCallback((sessionId: string) => {
    serviceRef.current?.joinTrainingSession(sessionId);
  }, []);

  const leaveTrainingSession = useCallback((sessionId: string) => {
    serviceRef.current?.leaveTrainingSession(sessionId);
  }, []);

  const sendNotification = useCallback((notification: Omit<TrainingNotification, 'id' | 'createdAt'>) => {
    serviceRef.current?.sendNotification(notification);
  }, []);

  const markNotificationRead = useCallback((notificationId: string) => {
    serviceRef.current?.markNotificationRead(notificationId);
    setState(prev => ({
      ...prev,
      notifications: prev.notifications.map(n =>
        n.id === notificationId ? { ...n, metadata: { ...n.metadata, read: true } } : n
      ),
      connectionStats: {
        ...prev.connectionStats,
        unreadNotificationsCount: Math.max(0, prev.connectionStats.unreadNotificationsCount - 1)
      }
    }));
  }, []);

  const getUnreadNotifications = useCallback(() => {
    return state.notifications.filter(n => !n.metadata?.read);
  }, [state.notifications]);

  const startModelTraining = useCallback((sessionId: string, modelConfig: any) => {
    serviceRef.current?.startModelTraining(sessionId, modelConfig);
  }, []);

  const pauseModelTraining = useCallback((sessionId: string) => {
    serviceRef.current?.pauseModelTraining(sessionId);
  }, []);

  const approveClip = useCallback((clipId: string, videoId: string) => {
    serviceRef.current?.approveClip(clipId, videoId);
  }, []);

  const rejectClip = useCallback((clipId: string, videoId: string, reason?: string) => {
    serviceRef.current?.rejectClip(clipId, videoId, reason);
  }, []);

  const sendMessage = useCallback((message: string, context: string, mentions?: string[]) => {
    serviceRef.current?.sendMessage(message, context, mentions);
  }, []);

  const sendVoiceComment = useCallback((audioBlob: Blob, context: string, duration: number) => {
    serviceRef.current?.sendVoiceComment(audioBlob, context, duration);
  }, []);

  const isUserOnline = useCallback((userId: string) => {
    return state.onlineUsers.some(u => u.id === userId);
  }, [state.onlineUsers]);

  const getUserById = useCallback((userId: string) => {
    return state.onlineUsers.find(u => u.id === userId);
  }, [state.onlineUsers]);

  const getConnectionHealth = useCallback(() => {
    return serviceRef.current?.isConnectionActive() || false;
  }, []);

  return {
    state,
    connect,
    disconnect,
    reconnect,
    updateStatus,
    setCurrentVideo,
    updateCursor,
    setTyping,
    syncVideoTime,
    addAnnotation,
    updateAnnotation,
    resolveAnnotation,
    getVideoAnnotations,
    createTrainingSession,
    joinTrainingSession,
    leaveTrainingSession,
    sendNotification,
    markNotificationRead,
    getUnreadNotifications,
    startModelTraining,
    pauseModelTraining,
    approveClip,
    rejectClip,
    sendMessage,
    sendVoiceComment,
    isUserOnline,
    getUserById,
    getConnectionHealth
  };
}

// Utility function to generate consistent user colors
function generateUserColor(userId: string): string {
  const colors = [
    '#3B82F6', '#EF4444', '#10B981', '#F59E0B', '#8B5CF6',
    '#06B6D4', '#F97316', '#84CC16', '#EC4899', '#6366F1'
  ];
  
  let hash = 0;
  for (let i = 0; i < userId.length; i++) {
    hash = userId.charCodeAt(i) + ((hash << 5) - hash);
  }
  
  return colors[Math.abs(hash) % colors.length];
}