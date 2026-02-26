import pathlib
import glob
import pandas as pd
import numpy as np
import tensorflow as tf
import pretty_midi
from symphony.preproccesing.preprocessing import midi_to_notes

# DS Agent findings: step (36.7%) and velocity (29.9%) are most predictive;
# all features must be normalized for stable LSTM training.
KEY_ORDER = ['pitch', 'step', 'duration', 'velocity']
VOCAB_SIZE = 128        # MIDI pitch range
MAX_STEP = 2.0          # cap step normalization at 2 seconds
MAX_DURATION = 2.0      # cap duration normalization at 2 seconds
MAX_VELOCITY = 127.0    # MIDI velocity range


def download_maestro_dataset():
    data_dir = pathlib.Path('../../data/maestro-v2.0.0')
    if not data_dir.exists():
        tf.keras.utils.get_file(
            'maestro-v2.0.0-midi.zip',
            origin='https://storage.googleapis.com/magentadata/datasets/maestro/v2.0.0/maestro-v2.0.0-midi.zip',
            extract=True,
            cache_dir='.', cache_subdir='data',
        )


def load_midi_files(data_dir, num_files):
    directory = str(f'{data_dir}/**/*.mid*')
    print(f'Searching: {directory}')  # fixed: was `print(dir)` (printed built-in)
    filenames = glob.glob(directory)
    print('Number of files:', len(filenames))

    all_notes = []
    for f in filenames[:num_files]:
        notes = midi_to_notes(f)
        all_notes.append(notes)

    all_notes = pd.concat(all_notes)
    n_notes = len(all_notes)
    print('Number of notes parsed:', n_notes)

    train_notes = np.stack([all_notes[key] for key in KEY_ORDER], axis=1)
    return tf.data.Dataset.from_tensor_slices(train_notes)


def create_sequences(
    dataset: tf.data.Dataset,
    seq_length: int,
    vocab_size: int = VOCAB_SIZE,
    max_step: float = MAX_STEP,
    max_duration: float = MAX_DURATION,
    max_velocity: float = MAX_VELOCITY,
) -> tf.data.Dataset:
    """Returns TF Dataset of (sequence, labels) pairs with all features normalized.

    DS Agent insight: normalizing only pitch while leaving step/duration/velocity
    raw creates scale imbalance that destabilizes LSTM gradients.
    """
    seq_length = seq_length + 1  # +1 to include the label step

    windows = dataset.window(seq_length, shift=1, stride=1, drop_remainder=True)
    flatten = lambda x: x.batch(seq_length, drop_remainder=True)
    sequences = windows.flat_map(flatten)

    # Normalize all features into [0, 1] range
    scale_vector = tf.constant(
        [vocab_size, max_step, max_duration, max_velocity], dtype=tf.float32
    )

    def split_labels(sequences):
        inputs = sequences[:-1]
        labels_dense = sequences[-1]
        labels = {key: labels_dense[i] for i, key in enumerate(KEY_ORDER)}
        normalized_inputs = inputs / scale_vector
        return normalized_inputs, labels

    return sequences.map(split_labels, num_parallel_calls=tf.data.AUTOTUNE)


if __name__ == "__main__":
    data_dir = '/Users/juan-garassino/Code/le-wagon/symphony/data/maestro-v2.0.0'

    num_files = 5
    seq_length = 25

    dataset = load_midi_files(data_dir, num_files)
    sequence_dataset = create_sequences(dataset, seq_length)
