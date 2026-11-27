MARKER_START = "<<<IOC_CHUNK"
MARKER_END = "<<<IOC_END_OF_CHUNK>>>"


def generate_prompt(retrieved, error_log) -> str:

    context = "\n".join(
        [
            (
                f"{MARKER_START} path=h['path']>>>\n"
                f"{h['text']}\n"
                f"{MARKER_END}\n"
            )
            for h in retrieved["hits"]
        ]
    )

    return (
        f"Previous Attempts:\n{error_log if error_log else "None"}\n"
        f"Context:\n{context}\n\n"
        f"Question: {retrieved["query"]}\n"
        f"Answer:"
    )
