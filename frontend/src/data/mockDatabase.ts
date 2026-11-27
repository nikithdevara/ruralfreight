import { MOCK_POOLING_GROUPS, MOCK_SHIPMENTS, MOCK_VEHICLES } from './mockLogistics';
import { MOCK_LOCATIONS } from './mockLocations';
import { MOCK_USERS_BY_ROLE } from './mockUsers';
import type {
  LocationAddress,
  PoolingGroup,
  Shipment,
  User,
  UserRole,
  Vehicle,
} from '@/types';

export interface StopConfirmationProof {
  method: 'otp' | 'photo' | 'signature';
  otpEntered?: string;
  photoName?: string;
  signatureDataUrl?: string;
  recipientName?: string;
  confirmedAt: string;
}

export interface DriverTripStop {
  id: string;
  sequence: number;
  stopType: 'pickup' | 'delivery';
  businessName: string;
  shipmentCode: string;
  location: LocationAddress;
  contactName: string;
  contactPhone: string;
  windowLabel: string;
  cargoSummary: string;
  status: 'pending' | 'arrived' | 'completed';
  podOtp?: string;
  confirmationProof?: StopConfirmationProof;
  issueNote?: string;
}

export interface DriverTrip {
  id: string;
  code: string;
  vehicleNumber: string;
  vehicleModel: string;
  corridorLabel: string;
  scheduledDate: string;
  totalDistanceKm: number;
  totalWeightKg: number;
  status: 'assigned' | 'in_progress' | 'completed';
  stops: DriverTripStop[];
}

export interface AdminUserRecord extends User {
  verificationStatus: 'verified' | 'pending' | 'rejected';
  documentRef: string;
}

const initialAdminUsers: AdminUserRecord[] = [
  {
    ...MOCK_USERS_BY_ROLE.business,
    organizationName: 'Sri Lakshmi Rice Mill',
    verificationStatus: 'verified',
    documentRef: 'GST-37AABCS1429B1Z',
  },
  {
    id: 'usr-biz-02',
    fullName: 'Padmavathi Devi',
    email: 'ops@greenharvestagro.in',
    phone: '+91 98482 55110',
    role: 'business' as UserRole,
    organizationName: 'GreenHarvest Agro Foods',
    locationLabel: 'Tenali, AP',
    avatarInitials: 'PD',
    isActive: true,
    createdAt: '2026-10-08T10:00:00Z',
    verificationStatus: 'pending',
    documentRef: 'UDYAM-AP-07-001928',
  },
  {
    ...MOCK_USERS_BY_ROLE.transporter,
    verificationStatus: 'verified',
    documentRef: 'AP-TRANS-88210',
  },
  {
    ...MOCK_USERS_BY_ROLE.driver,
    verificationStatus: 'verified',
    documentRef: 'DL-AP07-2021004821',
  },
];

const initialTrips: DriverTrip[] = [
  {
    id: 'trip-01',
    code: 'TRIP-AP-108',
    vehicleNumber: 'AP-07-TX-4821',
    vehicleModel: 'Tata Ace Gold Diesel',
    corridorLabel: 'Tenali → Guntur → Vijayawada Autonagar',
    scheduledDate: '2026-11-28',
    totalDistanceKm: 58.4,
    totalWeightKg: 970,
    status: 'assigned',
    stops: [
      {
        id: 'stp-01',
        sequence: 1,
        stopType: 'pickup',
        businessName: 'GreenHarvest Agro Foods',
        shipmentCode: 'RF-TNL-2402',
        location: MOCK_LOCATIONS.tenaliMarket!,
        contactName: 'Padmavathi Devi',
        contactPhone: '+91 98482 55110',
        windowLabel: '07:00 AM – 08:00 AM',
        cargoSummary: '11 bags · Sona Masoori Rice (550 kg)',
        status: 'pending',
        podOtp: '4821',
      },
      {
        id: 'stp-02',
        sequence: 2,
        stopType: 'pickup',
        businessName: 'Sri Lakshmi Rice Mill',
        shipmentCode: 'RF-GNT-2401',
        location: MOCK_LOCATIONS.gunturYard!,
        contactName: 'Ramesh Naidu',
        contactPhone: '+91 98480 11223',
        windowLabel: '08:30 AM – 09:30 AM',
        cargoSummary: '14 bags · Dried Red Chilli (420 kg)',
        status: 'pending',
        podOtp: '7390',
      },
      {
        id: 'stp-03',
        sequence: 3,
        stopType: 'delivery',
        businessName: 'RuralMart Wholesale Hub',
        shipmentCode: 'RF-GNT-2401 / 2402',
        location: MOCK_LOCATIONS.vijayawadaHub!,
        contactName: 'Kiran Kumar',
        contactPhone: '+91 94401 66778',
        windowLabel: '10:30 AM – 12:00 PM',
        cargoSummary: '25 bags · Combined Pooled Cargo (970 kg)',
        status: 'pending',
        podOtp: '9044',
      },
    ],
  },
];

export const mockDatabase: {
  shipments: Shipment[];
  vehicles: Vehicle[];
  poolingGroups: PoolingGroup[];
  driverTrips: DriverTrip[];
  adminUsers: AdminUserRecord[];
} = {
  shipments: [...MOCK_SHIPMENTS],
  vehicles: [...MOCK_VEHICLES],
  poolingGroups: [...MOCK_POOLING_GROUPS],
  driverTrips: initialTrips,
  adminUsers: initialAdminUsers,
};
