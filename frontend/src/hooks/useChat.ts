import { useEffect, useRef, useState } from "react";

import {
  getConversations,
  getConversation,
  createConversation,
  streamMessage,
} from "../services/api";

import type {
  ConversationSummary,
  ConversationDetail,
  PendingExchange,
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

  const [pending, setPending] = useState<PendingExchange | null>(null);

  const controllerRef = useRef<AbortController | null>(null);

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
    content: string,
    onReply?: (reply: string) => void
): Promise<boolean> {

    const message = content.trim();

    if (
        busy ||
        controllerRef.current ||
        !activeConversation ||
        !message
    ) {
        return false;
    }

    const id = activeConversation.id;

    const controller = new AbortController();

    controllerRef.current = controller;

    setBusy("sending");
    setError(null);

    setPending({
        user: message,
        reply: "",
    });

    let completed = false;
    let generatedReply = "";

    try {
        await streamMessage(
            {
                conversation_id: id,
                message,
            },

            (delta) => {
                generatedReply += delta;

                setPending((previous) => {
                    if (!previous) return previous;

                    return {
                        ...previous,
                        reply: previous.reply + delta,
                    };
                });
            },

            controller.signal
        );

        completed = true;

    } catch (err) {

        if (controller.signal.aborted) {

            setError(
                "Generation stopped. Check saved history before retrying."
            );

        } else {

            setError(errorMessage(err));
        }

    } finally {

        // Reload authoritative database history.
        try {
            const updated = await getConversation(id);

            setActiveConversation(updated);

        } catch (err) {

            setError(
                completed
                    ? "Message saved, but history could not refresh."
                    : `Could not verify saved history: ${errorMessage(err)}`
            );
        }

        setPending(null);
        controllerRef.current = null;
        setBusy(null);
    }

    if (completed) {
        onReply?.(generatedReply);
    }
    return completed;
}

function cancelMessage() {
    controllerRef.current?.abort();
}

return {
    conversations,
    activeConversation,
    busy,
    error,
    pending,
    newConversation,
    submitMessage,
    cancelMessage,
    selectConversation,
}
}