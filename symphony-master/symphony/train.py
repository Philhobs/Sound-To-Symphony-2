from symphony.sourcing.sourcing import load_midi_files, create_sequences, KEY_ORDER
from symphony.model.model import MyModel
from symphony.model.generate import predict_next_note
from symphony.preproccesing.preprocessing import midi_to_notes, notes_to_midi
import tensorflow as tf
import numpy as np
import matplotlib.pyplot as plt
import glob
import pandas as pd

# ── Configuration ──────────────────────────────────────────────────────────────
DATA_DIR = '/Users/juan-garassino/Code/le-wagon/symphony/data/maestro-v2.0.0'
NUM_FILES = 5
SEQ_LENGTH = 25
VOCAB_SIZE = 128
BATCH_SIZE = 64
EPOCHS = 50
LEARNING_RATE = 0.005
DROPOUT_RATE = 0.3        # DS Agent: all complex models overfit; dropout is essential
TEMPERATURE = 2.0
NUM_PREDICTIONS = 120
VAL_SPLIT = 0.1           # 10% of sequences held out for validation

# ── Data loading ───────────────────────────────────────────────────────────────
filenames = glob.glob(str(f'{DATA_DIR}/**/*.mid*'))

all_notes = []
for f in filenames[:NUM_FILES]:
    print(f)
    notes = midi_to_notes(f)
    all_notes.append(notes)

all_notes = pd.concat(all_notes)
n_notes = len(all_notes)

train_notes = np.stack([all_notes[key] for key in KEY_ORDER], axis=1)
notes_ds = tf.data.Dataset.from_tensor_slices(train_notes)

# ── Sequence dataset ───────────────────────────────────────────────────────────
seq_ds = create_sequences(notes_ds, SEQ_LENGTH, vocab_size=VOCAB_SIZE)

# Train/validation split (DS Agent: always validate — never just train score)
n_sequences = n_notes - SEQ_LENGTH
n_val = max(1, int(n_sequences * VAL_SPLIT))
n_train = n_sequences - n_val

train_ds = (
    seq_ds
    .take(n_train)
    .shuffle(n_train)
    .batch(BATCH_SIZE, drop_remainder=True)
    .cache()
    .prefetch(tf.data.AUTOTUNE)
)

val_ds = (
    seq_ds
    .skip(n_train)
    .batch(BATCH_SIZE, drop_remainder=True)
    .cache()
    .prefetch(tf.data.AUTOTUNE)
)

# ── Model ──────────────────────────────────────────────────────────────────────
# Input shape: (seq_length, 4) — pitch, step, duration, velocity (all normalized)
input_shape = (SEQ_LENGTH, len(KEY_ORDER))

model_builder = MyModel(input_shape, SEQ_LENGTH, LEARNING_RATE, DROPOUT_RATE)
model = model_builder.build_model()
model = model_builder.compile_model(model)
model.summary()

# ── Training callbacks ─────────────────────────────────────────────────────────
callbacks = [
    tf.keras.callbacks.ModelCheckpoint(
        filepath='./training_checkpoints/ckpt_{epoch}',
        save_weights_only=True,
        monitor='val_loss',
        save_best_only=True,
    ),
    tf.keras.callbacks.EarlyStopping(
        monitor='val_loss',
        patience=5,
        verbose=1,
        restore_best_weights=True,
    ),
    # DS Agent: adaptive learning rate prevents stagnation
    tf.keras.callbacks.ReduceLROnPlateau(
        monitor='val_loss',
        factor=0.5,
        patience=3,
        min_lr=1e-6,
        verbose=1,
    ),
]

# ── Training ───────────────────────────────────────────────────────────────────
history = model.fit(
    train_ds,
    validation_data=val_ds,
    epochs=EPOCHS,
    callbacks=callbacks,
)

# Plot train vs validation loss to monitor overfitting
plt.figure(figsize=(10, 4))
plt.plot(history.epoch, history.history['loss'], label='train loss')
plt.plot(history.epoch, history.history['val_loss'], label='val loss')
plt.xlabel('Epoch')
plt.ylabel('Loss')
plt.legend()
plt.title('Training vs Validation Loss')
plt.tight_layout()
plt.savefig('./training_checkpoints/loss_curve.png')
plt.show()

# ── Generation ─────────────────────────────────────────────────────────────────
sample_file = filenames[1]
raw_notes = midi_to_notes(sample_file)

sample_notes = np.stack([raw_notes[key] for key in KEY_ORDER], axis=1)

# Normalize the seed sequence the same way as training
scale_vector = np.array([VOCAB_SIZE, 2.0, 2.0, 127.0])
input_notes = sample_notes[:SEQ_LENGTH] / scale_vector

generated_notes = []
prev_start = 0.0

for _ in range(NUM_PREDICTIONS):
    pitch, step, duration, velocity = predict_next_note(input_notes, model, TEMPERATURE)
    start = prev_start + step
    end = start + duration
    generated_notes.append((pitch, step, duration, velocity, start, end))

    input_note_normalized = np.array([pitch, step, duration, velocity]) / scale_vector
    input_notes = np.delete(input_notes, 0, axis=0)
    input_notes = np.append(input_notes, np.expand_dims(input_note_normalized, 0), axis=0)
    prev_start = start

generated_notes = pd.DataFrame(
    generated_notes, columns=[*KEY_ORDER, 'start', 'end']
)

print(generated_notes.head(10))
