import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  approveConnectorPairing,
  createConnector,
  deleteConnector,
  getConnectorPairing,
  importConnectorGames,
  listConnectorGames,
  listConnectors,
  revokeConnectorDevice,
  setConnectorEnabled,
  updateConnector,
} from "../api/connectors";
import type { ConnectorInput, ReportedGame } from "../api/types";

export const connectorsQueryKey = ["connectors"] as const;

export function useConnectors() {
  return useQuery({ queryKey: connectorsQueryKey, queryFn: listConnectors });
}

// What one connector reported, for the Games section of its page.
export function useConnectorGames(id: number) {
  return useQuery({
    queryKey: [...connectorsQueryKey, id, "games"],
    queryFn: () => listConnectorGames(id),
  });
}

// Every change refetches the list: a sync, a device or a pairing all show up there.
function useConnectorMutation<T, R>(mutationFn: (variables: T) => Promise<R>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: connectorsQueryKey }),
  });
}

export const useCreateConnector = () =>
  useConnectorMutation((input: ConnectorInput) => createConnector(input));

export const useUpdateConnector = () =>
  useConnectorMutation(({ id, input }: { id: number; input: ConnectorInput }) =>
    updateConnector(id, input)
  );

export const useSetConnectorEnabled = () =>
  useConnectorMutation(({ id, enabled }: { id: number; enabled: boolean }) =>
    setConnectorEnabled(id, enabled)
  );

export const useDeleteConnector = () => useConnectorMutation((id: number) => deleteConnector(id));

export const useRevokeConnectorDevice = () =>
  useConnectorMutation(({ connectorId, deviceId }: { connectorId: number; deviceId: number }) =>
    revokeConnectorDevice(connectorId, deviceId)
  );

export function useConnectorPairing(code: string) {
  return useQuery({
    queryKey: ["connectors", "pairing", code],
    queryFn: () => getConnectorPairing(code),
    enabled: code.length > 0,
    retry: false,
  });
}

export const useApproveConnectorPairing = () =>
  useConnectorMutation((code: string) => approveConnectorPairing(code));

export const useImportConnectorGames = () =>
  useConnectorMutation(({ id, games }: { id: number; games: ReportedGame[] }) =>
    importConnectorGames(id, games)
  );
