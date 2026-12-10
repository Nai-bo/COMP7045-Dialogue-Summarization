from summarizer import TextRankSummarizer, calculate_rouge


def test_textrank_returns_requested_number_of_sentences():
    text = (
        "Amanda: I baked cookies. Do you want some?\n"
        "Jerry: Sure!\n"
        "Amanda: I'll bring you some tomorrow."
    )
    summary = TextRankSummarizer().summarize(text, num_sentences=2)

    assert summary
    assert len(summary.split(".")) >= 2


def test_textrank_rejects_empty_text():
    try:
        TextRankSummarizer().summarize("   ")
    except ValueError as exc:
        assert "empty" in str(exc).lower()
    else:
        raise AssertionError("Expected ValueError for empty input")


def test_rouge_is_calculated_for_matching_text():
    result = calculate_rouge(
        prediction="Amanda baked cookies.",
        reference="Amanda baked cookies.",
    )

    assert result is not None
    assert result.rouge1 == 100.0
