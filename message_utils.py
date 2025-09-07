import re

# --- CONFIGURATION ---
MAX_WORDS_PER_MESSAGE = 20  # Maximum words per individual text message

def split_long_sentence(sentence):
    """Splits a sentence that's too long into smaller parts at natural break points."""
    parts = re.split(r'(,\s+|,(?=\s)|(?:\s+(?:and|but|or|so|because|since|while|when|if|that)\s+))', sentence)
    messages = []
    current = ""
    for part in parts:
        test = f"{current}{part}".strip()
        if len(test.split()) <= MAX_WORDS_PER_MESSAGE:
            current = test
        else:
            if current:
                messages.append(current.strip())
            current = part.strip()
    if current:
        messages.append(current.strip())
    return [msg for msg in messages if msg]

def merge_short_messages(messages):
    """Merges messages that are very short (< 5 words) with adjacent messages if possible."""
    if not messages:
        return messages
    merged = []
    i = 0
    while i < len(messages):
        current_msg = messages[i]
        # If current message is short and we can merge with next
        if (len(current_msg.split()) < 5 and
            i + 1 < len(messages) and
            len((current_msg + " " + messages[i + 1]).split()) <= MAX_WORDS_PER_MESSAGE):
            merged_msg = f"{current_msg} {messages[i + 1]}"
            merged.append(merged_msg)
            i += 2  # Skip next message since we merged it
        else:
            merged.append(current_msg)
            i += 1
    return merged

def break_into_realistic_messages(full_text):
    """
    Breaks a full AI response into multiple realistic text messages.
    """
    print(f"📝 Breaking full response into realistic text messages (max {MAX_WORDS_PER_MESSAGE} words each)...")
    sentences = re.split(r'(?<=[.!?])\s+', full_text.strip())
    messages = []
    current_message = ""
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        test_message = f"{current_message} {sentence}".strip()
        word_count = len(test_message.split())
        if word_count <= MAX_WORDS_PER_MESSAGE:
            current_message = test_message
        else:
            if current_message:
                messages.append(current_message)
                current_message = sentence
            else:
                messages.extend(split_long_sentence(sentence))
                current_message = ""
    if current_message:
        messages.append(current_message)
    
    final_messages = merge_short_messages(messages)
    print(f"✂️  Broke into {len(final_messages)} messages.")
    return final_messages