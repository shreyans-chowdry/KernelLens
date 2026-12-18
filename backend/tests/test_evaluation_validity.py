import pytest
from backend.app.ml.classifier import AnomalyClassifierPipeline


def fit(labels):
    normal = {"raw_text": "worker ready", "template_id": "normal"}
    anomaly = {"raw_text": "kernel panic", "template_id": "panic"}
    examples = [normal, anomaly]
    return AnomalyClassifierPipeline().train(
        examples * 10, [0, 1] * 10, [examples[y] for y in labels], labels
    )


@pytest.mark.parametrize("labels", [[0, 0], [1, 1]])
def test_one_class_has_no_auc(labels):
    assert fit(labels)["roc_auc"] is None


def test_two_classes_have_measured_auc():
    assert 0 <= fit([0, 1])["roc_auc"] <= 1


def test_empty_holdout_never_falls_back_to_training_data():
    with pytest.raises(ValueError, match="nonempty"):
        fit([])
