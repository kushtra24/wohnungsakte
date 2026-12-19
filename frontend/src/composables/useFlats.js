import { ref } from 'vue'

// Placeholder flats: the choice changes only the label, not the data. Real flats come in the next phase.
const flats = [
  { id: 1, label: 'Beispielgasse 7/31, 1100 Wien' },
  { id: 2, label: 'Lindengasse 14/8, 1070 Wien' },
  { id: 3, label: 'Hauptplatz 3/12, 4020 Linz' },
]
const current = ref(flats[0])

export function useFlats() {
  return { flats, current }
}
