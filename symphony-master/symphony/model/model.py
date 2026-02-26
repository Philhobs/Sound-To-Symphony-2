import tensorflow as tf
from symphony.model.loss.loss import mse_with_positive_pressure


class MyModel:
    def __init__(self, input_shape, seq_length, learning_rate=0.005, dropout_rate=0.3):
        self.input_shape = input_shape
        self.seq_length = seq_length
        self.learning_rate = learning_rate
        # DS Agent: complex models overfit severely (XGBoost: 0.83 train vs -0.37 test).
        # Dropout is essential to prevent the LSTM from memorizing sequences.
        self.dropout_rate = dropout_rate

    def build_model(self):
        inputs = tf.keras.Input(self.input_shape)

        # Stacked bidirectional LSTMs — bidirectionality captures both
        # forward (future context) and backward (past context) dependencies,
        # which are both present in musical sequences.
        x = tf.keras.layers.Bidirectional(
            tf.keras.layers.LSTM(128, return_sequences=True)
        )(inputs)
        x = tf.keras.layers.Dropout(self.dropout_rate)(x)

        x = tf.keras.layers.Bidirectional(
            tf.keras.layers.LSTM(64)
        )(x)
        x = tf.keras.layers.Dropout(self.dropout_rate)(x)

        outputs = {
            'pitch': tf.keras.layers.Dense(128, name='pitch')(x),
            'step': tf.keras.layers.Dense(1, name='step')(x),
            'duration': tf.keras.layers.Dense(1, name='duration')(x),
            # DS Agent: velocity is 2nd most predictive feature (29.9% importance)
            'velocity': tf.keras.layers.Dense(1, name='velocity')(x),
        }

        return tf.keras.Model(inputs, outputs)

    def compile_model(self, model):
        loss = {
            'pitch': tf.keras.losses.SparseCategoricalCrossentropy(from_logits=True),
            'step': mse_with_positive_pressure,
            'duration': mse_with_positive_pressure,
            'velocity': mse_with_positive_pressure,
        }
        # Loss weights reflect DS Agent feature importance:
        # step (36.7%), velocity (29.9%), pitch (17.9%), duration context-dependent.
        # Pitch weight is low because cross-entropy loss is already on a different scale.
        loss_weights = {
            'pitch': 0.05,
            'step': 1.0,
            'duration': 1.0,
            'velocity': 0.5,
        }
        optimizer = tf.keras.optimizers.Adam(learning_rate=self.learning_rate)
        model.compile(loss=loss, loss_weights=loss_weights, optimizer=optimizer)
        return model

    def get_summary(self, model):
        return model.summary()
