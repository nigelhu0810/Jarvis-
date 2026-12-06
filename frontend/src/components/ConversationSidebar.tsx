import type { ConversationSummary } from "../types/chat";

interface Props {
    conversations: ConversationSummary[];
    activeId: number | null;
    disabled: boolean;
    onSelect: (id: number) => void;
    onNew: () => void;
}

export default function ConversationSidebar({
    conversations,
    activeId,
    disabled,
    onSelect,
    onNew,
}: Props) {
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
                {conversations.map((conversation) => (
                    <button
                        key={conversation.id}
                        className={`conversation-item ${
                            activeId === conversation.id ? "active" : ""
                        }`}
                        onClick={() => onSelect(conversation.id)}
                        disabled={disabled}
                    >
                        {conversation.title}
                    </button>
                ))}
            </div>
        </aside>
    );
}