import type { ConversationSummary } from "../types/chat";

interface Props {
    conversations: ConversationSummary[];
    activeId: number | null;
    disabled: boolean;
    onSelect: (id: number) => void;
    onNew: () => void;
    onRename: (id: number, title: string) => Promise<void>;
    onDelete: (id: number) => Promise<void>;
}

export default function ConversationSidebar({
    conversations,
    activeId,
    disabled,
    onSelect,
    onNew,
    onRename,
    onDelete,
}: Props) {
    function handleRename(
    id: number,
    currentTitle: string
) {

    const title = window.prompt(
        "Rename conversation:",
        currentTitle
    );

    if (title === null || !title.trim()) {
        return;
    }

    void onRename(id, title.trim());
}


function handleDelete(
    id: number,
    title: string
) {

    const confirmed = window.confirm(
        `Delete "${title}" and all its messages?\n\n` +
        "This action cannot be undone."
    );

    if (!confirmed) return;

    void onDelete(id);
}
    return (
        <aside className="sidebar">
            <h2>J.A.R.V.I.S</h2>

            <p className="subtitle">
                Personal Intelligence System
            </p>

            <button
                className="new-conversation"
                onClick={onNew}
                disabled={disabled}
            >
                + New Conversation
            </button>

            <h3>Conversations</h3>
            
            <div className="conversation-list">
                {conversations.map(conversation => (

    <div
        className={`conversation-row ${
            activeId === conversation.id
                ? "active"
                : ""
        }`}
        key={conversation.id}
    >

        <button
            className="conversation-select"
            disabled={disabled}
            onClick={() =>
                onSelect(conversation.id)
            }
        >
            {conversation.title}
        </button>

        <div className="conversation-actions">

            <button
                className="conversation-action"
                title="Rename conversation"
                aria-label="Rename conversation"
                disabled={disabled}
                onClick={() =>
                    handleRename(
                        conversation.id,
                        conversation.title
                    )
                }
            >
                ✎
            </button>

            <button
                className="conversation-action delete"
                title="Delete conversation"
                aria-label="Delete conversation"
                disabled={disabled}
                onClick={() =>
                    handleDelete(
                        conversation.id,
                        conversation.title
                    )
                }
            >
                ×
                        </button>

                    </div>

                </div>

            ))}
            </div>
        </aside>
    );
}