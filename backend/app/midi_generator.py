import pretty_midi

def events_to_midi(events, output_path, instrument_name="Acoustic Grand Piano"):
    pm = pretty_midi.PrettyMIDI()
    inst = pretty_midi.Instrument(program=0, name=instrument_name)
    for e in events:
        if not e.get("midi"): continue
        start, end = e["start_time"], e["end_time"] + 0.05
        inst.notes.append(pretty_midi.Note(velocity=100, pitch=int(round(e["midi"])), start=start, end=end))
    pm.instruments.append(inst)
    pm.write(output_path)
    return output_path
