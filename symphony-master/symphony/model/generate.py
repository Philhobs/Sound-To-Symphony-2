import tensorflow as tf
import numpy as np


def predict_next_note(
    notes: np.ndarray,
    model: tf.keras.Model,
    temperature: float = 1.0,
) -> tuple[int, float, float, int]:
    """Generate the next note as (pitch, step, duration, velocity).

    Args:
        notes: Input sequence of shape (seq_length, 4) — normalized
               [pitch, step, duration, velocity].
        model: Trained Keras model with pitch/step/duration/velocity outputs.
        temperature: Sampling temperature for pitch. Higher = more random.

    Returns:
        Tuple of (pitch, step, duration, velocity) in raw (unnormalized) space.
    """
    assert temperature > 0

    inputs = tf.expand_dims(notes, 0)
    predictions = model.predict(inputs, verbose=0)

    pitch_logits = predictions['pitch'] / temperature
    pitch = tf.squeeze(tf.random.categorical(pitch_logits, num_samples=1), axis=-1)

    step = tf.maximum(0.0, tf.squeeze(predictions['step'], axis=-1))
    duration = tf.maximum(0.0, tf.squeeze(predictions['duration'], axis=-1))
    # Clamp velocity to valid MIDI range [1, 127]
    velocity = tf.cast(
        tf.clip_by_value(tf.squeeze(predictions['velocity'], axis=-1), 1, 127),
        tf.int32,
    )

    return int(pitch), float(step), float(duration), int(velocity)
