export interface GeoPoint {
  lat: number;
  lng: number;
}

export interface LocationAddress {
  id: string;
  label: string;
  addressLine: string;
  town: string;
  district: string;
  state: string;
  pincode: string;
  coordinates: GeoPoint;
}

export type BusinessCategory =
  | 'agriculture'
  | 'textiles'
  | 'fmcg_retail'
  | 'cold_produce'
  | 'hardware_inputs';

export interface Business {
  id: string;
  ownerUserId: string;
  name: string;
  gstNumber?: string;
  category: BusinessCategory;
  primaryAddress: LocationAddress;
  verified: boolean;
  createdAt: string;
}
