import { useEffect, useState } from "react";

import type {
    PersonalMemory
} from "../types/memory";

import {
    getMemories,
    updateMemory,
    deleteMemory
} from "../services/api";


interface MemoryPanelProps {
    onClose: () => void;
}


export function MemoryPanel({
    onClose
}: MemoryPanelProps) {

    const [memories, setMemories] =
        useState<PersonalMemory[]>([]);

    const [busy, setBusy] =
        useState(true);

    const [error, setError] =
        useState<string | null>(null);

    const [editingId, setEditingId] =
        useState<number | null>(null);

    const [draft, setDraft] =
        useState("");

    const [category, setCategory] =
        useState("all");


    useEffect(() => {

        let cancelled = false;

        async function initialize() {

            try {

                const result = await getMemories();

                if (!cancelled) {
                    setMemories(result);
                }

            } catch (err) {

                if (!cancelled) {

                    setError(
                        err instanceof Error
                            ? err.message
                            : "Could not load memories."
                    );
                }

            } finally {

                if (!cancelled) {
                    setBusy(false);
                }
            }
        }

        void initialize();

        return () => {
            cancelled = true;
        };

    }, []);


    function beginEdit(memory: PersonalMemory) {

        setEditingId(memory.id);
        setDraft(memory.content);
        setError(null);
    }


    async function refreshMemories() {

        setBusy(true);
        setError(null);
        setEditingId(null);

        try {

            const result = await getMemories();

            setMemories(result);

        } catch (err) {

            setError(
                err instanceof Error
                    ? err.message
                    : "Could not refresh memories."
            );

        } finally {
            setBusy(false);
        }
    }


    async function saveEdit(
        memory: PersonalMemory
    ) {

        const content = draft.trim();

        if (!content || content.length > 500) {
            return;
        }

        setBusy(true);
        setError(null);

        try {

            const updated = await updateMemory(
                memory.id,
                {
                    content,
                    expected_updated_at:
                        memory.updated_at
                }
            );

            setMemories(previous =>
                previous.map(item =>
                    item.id === updated.id
                        ? updated
                        : item
                )
            );

            setEditingId(null);

        } catch (err) {

            setError(
                err instanceof Error
                    ? err.message
                    : "Could not update memory."
            );

        } finally {
            setBusy(false);
        }
    }


    async function removeMemory(
        memory: PersonalMemory
    ) {

        const confirmed = window.confirm(
            `Delete this learned memory?\n\n${memory.content}`
        );

        if (!confirmed) return;

        setBusy(true);
        setError(null);

        try {

            await deleteMemory(memory.id);

            setMemories(previous =>
                previous.filter(
                    item => item.id !== memory.id
                )
            );

            if (editingId === memory.id) {
                setEditingId(null);
            }

        } catch (err) {

            setError(
                err instanceof Error
                    ? err.message
                    : "Could not delete memory."
            );

        } finally {
            setBusy(false);
        }
    }


    const visibleMemories = memories.filter(
        memory =>
            category === "all"
            || memory.category === category
    );


    return (

        <section className="memory-panel">

            <div className="memory-panel-header">

                <div>
                    <h2>Personal Memory Core</h2>
                    <p>
                        {memories.length} learned memories
                    </p>
                </div>

                <button
                    onClick={onClose}
                    disabled={busy}
                >
                    Return to chat
                </button>

            </div>


            {error && (
                <div className="error-banner">
                    {error}
                </div>
            )}


            <div className="memory-toolbar">

                <select
                    value={category}
                    onChange={event =>
                        setCategory(event.target.value)
                    }
                    disabled={busy}
                >
                    <option value="all">All memories</option>
                    <option value="fact">Facts</option>
                    <option value="preference">Preferences</option>
                    <option value="goal">Goals</option>
                    <option value="project">Projects</option>
                    <option value="decision">Decisions</option>
                </select>

                <button
                    onClick={refreshMemories}
                    disabled={busy}
                >
                    Refresh
                </button>

            </div>


            {busy && <p>Processing...</p>}


            {!busy && visibleMemories.length === 0 && (
                <p>No memories found.</p>
            )}


            <div className="memory-list">

                {visibleMemories.map(memory => (

                    <article
                        className="memory-card"
                        key={memory.id}
                    >

                        <div className="memory-card-header">

                            <span className="memory-category">
                                {memory.category}
                            </span>

                            <span className="memory-key">
                                {memory.key}
                            </span>

                        </div>


                        {editingId === memory.id ? (

                            <>

                                <textarea
                                    value={draft}
                                    onChange={event =>
                                        setDraft(
                                            event.target.value
                                        )
                                    }
                                    maxLength={500}
                                    disabled={busy}
                                />

                                <div className="memory-actions">

                                    <button
                                        disabled={busy}
                                        onClick={() =>
                                            setEditingId(null)
                                        }
                                    >
                                        Cancel
                                    </button>

                                    <button
                                        disabled={
                                            busy || !draft.trim()
                                        }
                                        onClick={() =>
                                            saveEdit(memory)
                                        }
                                    >
                                        Save
                                    </button>

                                </div>

                            </>

                        ) : (

                            <>

                                <p>{memory.content}</p>

                                <div className="memory-actions">

                                    <button
                                        disabled={busy}
                                        onClick={() =>
                                            beginEdit(memory)
                                        }
                                    >
                                        Edit
                                    </button>

                                    <button
                                        className="delete-memory"
                                        disabled={busy}
                                        onClick={() =>
                                            removeMemory(memory)
                                        }
                                    >
                                        Delete
                                    </button>

                                </div>

                            </>

                        )}


                        <small>
                            Updated: {
                                new Date(
                                    memory.updated_at
                                ).toLocaleString()
                            }
                        </small>

                    </article>

                ))}

            </div>

        </section>
    );
}