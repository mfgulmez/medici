export const hasHardwareAsync = async () => true;
export const isEnrolledAsync = async () => true;
export const authenticateAsync = async () => ({ success: true });

export const isAvailableAsync = async () => true;
export const getItemAsync = async () => null;
export const setItemAsync = async () => {};
export const deleteItemAsync = async () => {};

export default {
  hasHardwareAsync,
  isEnrolledAsync,
  authenticateAsync,
  isAvailableAsync,
  getItemAsync,
  setItemAsync,
  deleteItemAsync,
};
