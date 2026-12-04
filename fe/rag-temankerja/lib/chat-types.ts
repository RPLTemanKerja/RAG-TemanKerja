export type AnswerKind =
  | "grounded_answer"
  | "insufficient_evidence"
  | "clarification_needed"
  | "out_of_scope"
  | "service_unavailable"
  | "preview";

export interface CitationItem {
  chunk_id: string;
  law_title: string;
  article: string;
  paragraph?: string;
  official_url?: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  answerKind?: AnswerKind;
  citations?: CitationItem[];
  needsClarification?: boolean;
}

export interface TopicNode {
  id: string;
  label: string;
  prompt?: string;
  children?: TopicNode[];
}

export const GUIDED_TOPICS: TopicNode[] = [
  { id: "phk", label: "PHK & Pesangon",
    children: [
      { id: "phk-sepihak", label: "PHK tanpa pesangon",
        children: [
          { id: "phk-sepihak-pkwtt", label: "Status karyawan tetap (PKWTT)", prompt: "Saya pekerja tetap (PKWTT) dan di-PHK sepihak tanpa diberikan pesangon, apa hak saya?", },
          { id: "phk-sepihak-prosedur", label: "Belum ada surat resmi PHK", prompt: "Saya diberhentikan sepihak secara lisan tanpa surat resmi dan tanpa pesangon, bagaimana langkahnya?", },
          { id: "phk-sepihak-upmk", label: "Perhitungan uang penghargaan masa kerja", prompt: "Bagaimana ketentuan uang pesangon dan uang penghargaan masa kerja saat terjadi PHK?", },
        ],
      },
      { id: "phk-efisiensi", label: "PHK efisiensi / tutup", prompt: "Perusahaan melakukan PHK karena alasan efisiensi, apa hak kompensasi yang wajib diterima pekerja?", },
      { id: "phk-resign", label: "Mengundurkan diri (resign)", prompt: "Jika pekerja mengundurkan diri secara sukarela, hak apa saja yang tetap bisa diterima?", },
      { id: "phk-mangkir", label: "Dianggap mangkir", prompt: "Bagaimana aturan PHK karena pekerja dianggap mangkir dan syarat pemanggilannya?", },
      { id: "phk-pensiun", label: "Memasuki usia pensiun", prompt: "Apa hak pekerja yang di-PHK karena memasuki usia pensiun?", },
    ],
  },
  { id: "pkwt", label: "Kompensasi PKWT",
    children: [
      { id: "pkwt-habis", label: "Kontrak habis tidak diperpanjang", prompt: "Kontrak kerja PKWT saya habis dan tidak diperpanjang, apakah saya berhak atas uang kompensasi?", },
      { id: "pkwt-diputus", label: "Diputus sebelum kontrak habis", prompt: "Kontrak PKWT saya diputus sepihak sebelum masa kontrak selesai, bagaimana aturannya?", },
      { id: "pkwt-berulang", label: "Kontrak diperpanjang berulang", prompt: "Bagaimana batasan durasi dan perpanjangan kontrak PKWT menurut peraturan ketenagakerjaan?", },
    ],
  },
  { id: "upah", label: "Upah & Lembur",
    children: [
      { id: "upah-lembur", label: "Lembur tidak dibayar", prompt: "Saya sering bekerja melebihi jam kerja tanpa upah lembur, bagaimana ketentuannya?", },
      { id: "upah-ump", label: "Upah di bawah UMP/UMK", prompt: "Gaji yang saya terima di bawah UMP/UMK daerah, apa dasar hukum yang mengaturnya?", },
      { id: "upah-potong", label: "Pemotongan gaji sepihak", prompt: "Perusahaan memotong gaji saya secara sepihak, dalam kondisi apa pemotongan upah diperbolehkan?", },
    ],
  },
  { id: "cuti", label: "Cuti Haid & Melahirkan",
    children: [
      { id: "cuti-haid", label: "Hak cuti haid", prompt: "Apa dasar hukum hak cuti haid bagi pekerja perempuan dan apakah upah tetap dibayar?", },
      { id: "cuti-melahirkan", label: "Cuti melahirkan & keguguran", prompt: "Berapa lama hak istirahat melahirkan atau keguguran menurut undang-undang ketenagakerjaan?", },
    ],
  },
  {
    id: "bpjs",
    label: "BPJS Ketenagakerjaan",
    children: [
      { id: "bpjs-belum", label: "Belum didaftarkan perusahaan", prompt: "Apakah perusahaan wajib mendaftarkan pekerja ke program jaminan sosial ketenagakerjaan?", },
      { id: "bpjs-jht", label: "Pencairan JHT setelah PHK/resign", prompt: "Bagaimana ketentuan pencairan Jaminan Hari Tua (JHT) setelah berhenti bekerja atau terkena PHK?", },
    ],
  },
];