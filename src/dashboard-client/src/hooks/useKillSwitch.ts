import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { portfolioApi } from '../services/api';
import { toast } from 'sonner';

export interface KillSwitchStatus {
  is_tripped: boolean;
  tripped_at?: string | null;
  tripped_by?: string | null;
  reason?: string | null;
}

export function useKillSwitch() {
  const queryClient = useQueryClient();

  const query = useQuery<KillSwitchStatus>({
    queryKey: ['killSwitchStatus'],
    queryFn: async () => {
      const res: any = await portfolioApi.getKillSwitch();
      return res;
    },
    refetchInterval: 10000,
  });

  const mutation = useMutation({
    mutationFn: async ({ tripped, reason }: { tripped: boolean; reason?: string }) => {
      return portfolioApi.setKillSwitch(tripped, reason);
    },
    onSuccess: (_, vars) => {
      queryClient.invalidateQueries({ queryKey: ['killSwitchStatus'] });
      if (vars.tripped) {
        toast.error(
          'Acil Durum Kilidi (Kill-Switch) DEVREYE ALINDI! Tüm alış emirleri durduruldu.'
        );
      } else {
        toast.success('Acil Durum Kilidi kaldırıldı. Normal emir akışı aktif.');
      }
    },
    onError: (err: any) => {
      toast.error(err?.response?.data?.detail || 'Acil durum kilidi işlemi başarısız oldu.');
    },
  });

  return {
    ...query,
    isTripped: Boolean(query.data?.is_tripped),
    killSwitchData: query.data,
    toggleKillSwitch: async (tripped: boolean, reason?: string) => {
      await mutation.mutateAsync({ tripped, reason });
    },
    isToggling: mutation.isPending,
  };
}
