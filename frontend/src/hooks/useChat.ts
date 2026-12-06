import { useEffect, useState } from "react";

import {
  getConversations,
  getConversation,
  createConversation,
  sendMessage,
} from "../services/api";

import type {
  ConversationSummary,
  ConversationDetail,
} from "../types/chat";

type BusyState = "loading" | "creating" | "sending" | null;

function errorMessage(error: unknown): string {
  return error instanceof Error
    ? error.message
    : "An unexpected error occurred.";
}

export function useChat() {
  const [conversations, setConversations] =
    useState<ConversationSummary[]>([]);

  const [activeConversation, setActiveConversation] =
    useState<ConversationDetail | null>(null);

  const [busy, setBusy] =
    useState<BusyState>("loading");

  const [error, setError] =
    useState<string | null>(null);

  // 1. Load saved conversations when the app opens.
  useEffect(() => {
    let cancelled = false;

    async function initialize() {
      try {
        const saved = await getConversations();

        if (cancelled) return;

        setConversations(saved);

        if (saved.length > 0) {
          const conversation =
            await getConversation(saved[0].id);

          if (!cancelled) {
            setActiveConversation(conversation);
          }
        }
      } catch (err) {
        if (!cancelled) {
          setError(errorMessage(err));
        }
      } finally {
        if (!cancelled) {
          setBusy(null);
        }
      }
    }

    void initialize();

    return () => {
      cancelled = true;
    };
  }, []);

  // 2. Select an existing conversation.
  async function selectConversation(id: number) {
    if (busy) return;

    setBusy("loading");
    setError(null);

    try {
      const conversation = await getConversation(id);
      setActiveConversation(conversation);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(null);
    }
  }

  // 3. Create a new conversation.
  async function newConversation() {
    if (busy) return;

    setBusy("creating");
    setError(null);

    try {
      const conversation =
        await createConversation("New conversation");

      setConversations((previous) => [
        conversation,
        ...previous,
      ]);

      setActiveConversation({
        ...conversation,
        messages: [],
      });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(null);
    }
  }

  // 4. Send a message to JARVIS.
  async function submitMessage(
    content: string
  ): Promise<boolean> {
    if (busy || !activeConversation || !content.trim()) {
      return false;
    }

    const id = activeConversation.id;

    setBusy("sending");
    setError(null);

    try {
      await sendMessage({
        conversation_id: id,
        message: content.trim(),
      });

      // Fetch the authoritative saved messages.
      try {
        const updated = await getConversation(id);
        setActiveConversation(updated);
      } catch (err) {
        setError(
          `Message saved, but history could not refresh: ${errorMessage(err)}`
        );
      }

      return true;
    } catch (err) {
      setError(errorMessage(err));
      return false;
    } finally {
      setBusy(null);
    }
  }

  return {
    conversations,
    activeConversation,
    busy,
    error,
    selectConversation,
    newConversation,
    submitMessage,
  };
}