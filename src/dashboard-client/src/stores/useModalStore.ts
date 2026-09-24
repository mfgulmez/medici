import { create } from 'zustand';
import { devtools } from 'zustand/middleware';

export interface ModalState {
  activeModal: string | null;
  modalData: any;
  openModal: (name: string, data?: any) => void;
  closeModal: () => void;
}

export const useModalStore = create<ModalState>()(
  devtools(
    (set) => ({
      activeModal: null,
      modalData: null,
      openModal: (name: string, data: any = null) =>
        set({ activeModal: name, modalData: data }, false, 'modal/openModal'),
      closeModal: () => set({ activeModal: null, modalData: null }, false, 'modal/closeModal'),
    }),
    { name: 'ModalStore', enabled: Boolean(import.meta.env.DEV) }
  )
);
