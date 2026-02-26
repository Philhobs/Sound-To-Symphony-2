import pandas as pd
import numpy as np
import collections
import pretty_midi
import glob

def midi_to_notes(midi_file: str) -> pd.DataFrame:
    pm = pretty_midi.PrettyMIDI(midi_file)
    instrument = pm.instruments[0]
    notes = collections.defaultdict(list)

    # Sort the notes by start time
    sorted_notes = sorted(instrument.notes, key=lambda note: note.start)
    prev_start = sorted_notes[0].start

    for note in sorted_notes:
        start = note.start
        end = note.end
        notes['pitch'].append(note.pitch)
        notes['start'].append(start)
        notes['end'].append(end)
        notes['step'].append(start - prev_start)
        notes['duration'].append(end - start)
        # DS Agent: velocity is the 2nd most predictive feature (29.9% importance)
        notes['velocity'].append(note.velocity)
        prev_start = start

    return pd.DataFrame({name: np.array(value) for name, value in notes.items()})

def notes_to_midi(
    notes: pd.DataFrame,
    out_file: str,
    instrument_name: str,
    default_velocity: int = 100,
    ) -> pretty_midi.PrettyMIDI:

    pm = pretty_midi.PrettyMIDI()
    instrument = pretty_midi.Instrument(
        program=pretty_midi.instrument_name_to_program(
            instrument_name))

    prev_start = 0
    for i, note in notes.iterrows():
        start = float(prev_start + note['step'])
        end = float(start + note['duration'])
        # Use per-note velocity if available, otherwise fall back to default
        vel = int(np.clip(note.get('velocity', default_velocity), 1, 127))
        note = pretty_midi.Note(
            velocity=vel,
            pitch=int(note['pitch']),
            start=start,
            end=end,
        )
        instrument.notes.append(note)
        prev_start = start

    pm.instruments.append(instrument)
    pm.write(out_file)
    return pm

if __name__ == "__main__":
    data_dir = '/Users/juan-garassino/Code/le-wagon/symphony/data/maestro-v2.0.0'
    filenames = glob.glob(str(f'{data_dir}/**/*.mid*'))
    print('Number of files:', len(filenames))
    sample_file = filenames[1]
    raw_notes = midi_to_notes(sample_file)
    raw_notes.head()
