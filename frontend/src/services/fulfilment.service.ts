import { apiClient } from '@/services/api';
import type {
  BuyerReceipt,
  BuyerReceiptCreateInput,
  CustodyEvent,
  CustodyEventCreateInput,
  Dispute,
  DisputeCreateInput,
  DisputeResolveInput,
  EnvironmentalImpact,
  EnvironmentalImpactCreateInput,
  FulfilmentListParams,
  Load,
  LoadCreateInput,
  LoadDeliverInput,
  LoadDispatchInput,
  Order,
  OrderAcceptInput,
  OrderCreateInput,
  RateCard,
  RateCardCreateInput,
  ServiceArea,
  ServiceAreaCreateInput,
  ShipmentCreateInput,
  ShipmentDispatchInput,
  ShipmentPublic,
  ShipmentRestricted,
  ShipmentScheduleInput,
  TransporterCreateInput,
  TransporterPermit,
  TransporterPermitCreateInput,
  TransporterPublic,
  TransporterRestricted,
  TransporterUpdateInput,
  Vehicle,
  VehicleCreateInput,
} from '@/types/fulfilment';

const BASE = '/fulfilment';

export const fulfilmentService = {
  // ── Transporter management (Module A) ──
  async registerTransporter(input: TransporterCreateInput): Promise<TransporterRestricted> {
    const response = await apiClient.post<TransporterRestricted>(
      `${BASE}/transporters`,
      input,
    );
    return response.data;
  },

  async listTransporters(): Promise<TransporterPublic[]> {
    const response = await apiClient.get<TransporterPublic[]>(`${BASE}/transporters`);
    return response.data;
  },

  async getTransporter(transporterId: string): Promise<TransporterRestricted> {
    const response = await apiClient.get<TransporterRestricted>(
      `${BASE}/transporters/${transporterId}`,
    );
    return response.data;
  },

  async updateTransporter(
    transporterId: string,
    input: TransporterUpdateInput,
  ): Promise<TransporterRestricted> {
    const response = await apiClient.patch<TransporterRestricted>(
      `${BASE}/transporters/${transporterId}`,
      input,
    );
    return response.data;
  },

  async verifyTransporter(transporterId: string): Promise<TransporterRestricted> {
    const response = await apiClient.post<TransporterRestricted>(
      `${BASE}/transporters/${transporterId}/verify`,
      {},
    );
    return response.data;
  },

  async createTransporterPermit(
    transporterId: string,
    input: TransporterPermitCreateInput,
  ): Promise<TransporterPermit> {
    const response = await apiClient.post<TransporterPermit>(
      `${BASE}/transporters/${transporterId}/permits`,
      input,
    );
    return response.data;
  },

  async listTransporterPermits(transporterId: string): Promise<TransporterPermit[]> {
    const response = await apiClient.get<TransporterPermit[]>(
      `${BASE}/transporters/${transporterId}/permits`,
    );
    return response.data;
  },

  async createServiceArea(
    transporterId: string,
    input: ServiceAreaCreateInput,
  ): Promise<ServiceArea> {
    const response = await apiClient.post<ServiceArea>(
      `${BASE}/transporters/${transporterId}/service-areas`,
      input,
    );
    return response.data;
  },

  async listServiceAreas(transporterId: string): Promise<ServiceArea[]> {
    const response = await apiClient.get<ServiceArea[]>(
      `${BASE}/transporters/${transporterId}/service-areas`,
    );
    return response.data;
  },

  async createVehicle(
    transporterId: string,
    input: VehicleCreateInput,
  ): Promise<Vehicle> {
    const response = await apiClient.post<Vehicle>(
      `${BASE}/transporters/${transporterId}/vehicles`,
      input,
    );
    return response.data;
  },

  async listVehicles(transporterId: string): Promise<Vehicle[]> {
    const response = await apiClient.get<Vehicle[]>(
      `${BASE}/transporters/${transporterId}/vehicles`,
    );
    return response.data;
  },

  async createRateCard(
    transporterId: string,
    input: RateCardCreateInput,
  ): Promise<RateCard> {
    const response = await apiClient.post<RateCard>(
      `${BASE}/transporters/${transporterId}/rate-cards`,
      input,
    );
    return response.data;
  },

  async listRateCards(transporterId: string): Promise<RateCard[]> {
    const response = await apiClient.get<RateCard[]>(
      `${BASE}/transporters/${transporterId}/rate-cards`,
    );
    return response.data;
  },

  // ── Order / Shipment management (Module B) ──
  async createOrder(input: OrderCreateInput): Promise<Order> {
    const response = await apiClient.post<Order>(`${BASE}/orders`, input);
    return response.data;
  },

  async acceptOrder(orderId: string, input: OrderAcceptInput): Promise<Order> {
    const response = await apiClient.post<Order>(
      `${BASE}/orders/${orderId}/accept`,
      input,
    );
    return response.data;
  },

  async getOrder(orderId: string): Promise<Order> {
    const response = await apiClient.get<Order>(`${BASE}/orders/${orderId}`);
    return response.data;
  },

  async createShipment(input: ShipmentCreateInput): Promise<ShipmentRestricted> {
    const response = await apiClient.post<ShipmentRestricted>(
      `${BASE}/shipments`,
      input,
    );
    return response.data;
  },

  async listShipments(params?: FulfilmentListParams): Promise<ShipmentPublic[]> {
    const response = await apiClient.get<ShipmentPublic[]>(`${BASE}/shipments`, {
      params,
    });
    return response.data;
  },

  async getShipment(shipmentId: string): Promise<ShipmentPublic> {
    const response = await apiClient.get<ShipmentPublic>(
      `${BASE}/shipments/${shipmentId}`,
    );
    return response.data;
  },

  async scheduleShipment(
    shipmentId: string,
    input: ShipmentScheduleInput,
  ): Promise<ShipmentPublic> {
    const response = await apiClient.patch<ShipmentPublic>(
      `${BASE}/shipments/${shipmentId}/schedule`,
      input,
    );
    return response.data;
  },

  async dispatchShipment(
    shipmentId: string,
    input: ShipmentDispatchInput,
  ): Promise<ShipmentPublic> {
    const response = await apiClient.post<ShipmentPublic>(
      `${BASE}/shipments/${shipmentId}/dispatch`,
      input,
    );
    return response.data;
  },

  async cancelShipment(
    shipmentId: string,
    input: { cancellation_reason: string },
  ): Promise<ShipmentPublic> {
    const response = await apiClient.post<ShipmentPublic>(
      `${BASE}/shipments/${shipmentId}/cancel`,
      input,
    );
    return response.data;
  },

  // ── Load management (Module C) ──
  async createLoad(
    shipmentId: string,
    input: LoadCreateInput,
  ): Promise<Load> {
    const response = await apiClient.post<Load>(
      `${BASE}/shipments/${shipmentId}/loads`,
      input,
    );
    return response.data;
  },

  async listLoads(shipmentId: string): Promise<Load[]> {
    const response = await apiClient.get<Load[]>(
      `${BASE}/shipments/${shipmentId}/loads`,
    );
    return response.data;
  },

  async getLoad(loadId: string): Promise<Load> {
    const response = await apiClient.get<Load>(`${BASE}/loads/${loadId}`);
    return response.data;
  },

  async dispatchLoad(loadId: string, input: LoadDispatchInput): Promise<Load> {
    const response = await apiClient.patch<Load>(
      `${BASE}/loads/${loadId}/dispatch`,
      input,
    );
    return response.data;
  },

  async deliverLoad(loadId: string, input: LoadDeliverInput): Promise<Load> {
    const response = await apiClient.patch<Load>(
      `${BASE}/loads/${loadId}/deliver`,
      input,
    );
    return response.data;
  },

  // ── Chain of custody (Module D) ──
  async appendCustodyEvent(input: CustodyEventCreateInput): Promise<CustodyEvent> {
    const response = await apiClient.post<CustodyEvent>(
      `${BASE}/custody-events`,
      input,
    );
    return response.data;
  },

  async listCustodyEvents(params: {
    shipment_id?: string;
    order_id?: string;
  }): Promise<CustodyEvent[]> {
    const response = await apiClient.get<CustodyEvent[]>(`${BASE}/custody-events`, {
      params,
    });
    return response.data;
  },

  // ── Buyer receipt (Module E) ──
  async recordBuyerReceipt(input: BuyerReceiptCreateInput): Promise<BuyerReceipt> {
    const response = await apiClient.post<BuyerReceipt>(
      `${BASE}/buyer-receipts`,
      input,
    );
    return response.data;
  },

  async listBuyerReceipts(shipmentId: string): Promise<BuyerReceipt[]> {
    const response = await apiClient.get<BuyerReceipt[]>(
      `${BASE}/buyer-receipts`,
      { params: { shipment_id: shipmentId } },
    );
    return response.data;
  },

  // ── Disputes (Module F) ──
  async createDispute(input: DisputeCreateInput): Promise<Dispute> {
    const response = await apiClient.post<Dispute>(`${BASE}/disputes`, input);
    return response.data;
  },

  async listDisputes(params?: { organisation_id?: string }): Promise<Dispute[]> {
    const response = await apiClient.get<Dispute[]>(`${BASE}/disputes`, {
      params,
    });
    return response.data;
  },

  async resolveDispute(
    disputeId: string,
    input: DisputeResolveInput,
  ): Promise<Dispute> {
    const response = await apiClient.patch<Dispute>(
      `${BASE}/disputes/${disputeId}/resolve`,
      input,
    );
    return response.data;
  },

  // ── Environmental impact (Module I) ──
  async recordEnvironmentalImpact(
    input: EnvironmentalImpactCreateInput,
  ): Promise<EnvironmentalImpact> {
    const response = await apiClient.post<EnvironmentalImpact>(
      `${BASE}/environmental-impacts`,
      input,
    );
    return response.data;
  },

  async listEnvironmentalImpacts(shipmentId: string): Promise<EnvironmentalImpact[]> {
    const response = await apiClient.get<EnvironmentalImpact[]>(
      `${BASE}/environmental-impacts`,
      { params: { shipment_id: shipmentId } },
    );
    return response.data;
  },
};
