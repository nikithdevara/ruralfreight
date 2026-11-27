import type { UserRole } from '@/types';

export interface NavItemConfig {
  label: string;
  path: string;
  iconName:
    | 'LayoutDashboard'
    | 'PackagePlus'
    | 'Package'
    | 'GitCompare'
    | 'Layers'
    | 'CheckCircle2'
    | 'Radar'
    | 'History'
    | 'Bell'
    | 'Building2'
    | 'Truck'
    | 'ClipboardCheck'
    | 'Route'
    | 'Wallet'
    | 'Navigation'
    | 'User'
    | 'Users'
    | 'FileCheck2'
    | 'Activity'
    | 'MessageSquareWarning'
    | 'BarChart3'
    | 'Settings';
  badge?: string;
  description?: string;
}

export interface RolePortalMeta {
  role: UserRole;
  portalName: string;
  subtitle: string;
  navItems: NavItemConfig[];
}

export const ROLE_NAVIGATION: Record<UserRole, RolePortalMeta> = {
  business: {
    role: 'business',
    portalName: 'Business Portal',
    subtitle: 'Shipper & Cargo Workspace',
    navItems: [
      { label: 'Dashboard', path: '/business/dashboard', iconName: 'LayoutDashboard' },
      {
        label: 'My Shipments',
        path: '/business/shipments',
        iconName: 'Package',
        description: 'Search, filter, and manage all submitted and active shipments.',
      },
      {
        label: 'Create Shipment',
        path: '/business/shipments/new',
        iconName: 'PackagePlus',
        description: 'Multi-step shipment creation with pickup, delivery, and cargo specs.',
      },
      {
        label: 'Compatible Shipments',
        path: '/business/compatible-shipments',
        iconName: 'GitCompare',
        badge: 'Demo',
        description: 'Inspect compatible corridor shipments and illustrative match scores.',
      },
      {
        label: 'Pooling Proposals',
        path: '/business/pooling',
        iconName: 'Layers',
        description: 'Review shared vehicle groups, routes, and solo-vs-pooled cost comparisons.',
      },
      {
        label: 'My Bookings',
        path: '/business/bookings',
        iconName: 'CheckCircle2',
        description: 'Confirmed bookings across upcoming, active, and completed trips.',
      },
      {
        label: 'Tracking',
        path: '/business/tracking/shp-101',
        iconName: 'Radar',
        description: 'Shipment milestone timeline, assigned vehicle, and route status.',
      },
      {
        label: 'Delivery History',
        path: '/business/history',
        iconName: 'History',
        description: 'Completed and cancelled shipments archive.',
      },
      {
        label: 'Notifications',
        path: '/business/notifications',
        iconName: 'Bell',
        description: 'Pooling alerts, proposal approvals, and delivery updates.',
      },
      {
        label: 'Business Profile',
        path: '/business/profile',
        iconName: 'Building2',
        description: 'Manage firm registration, GST, primary yard address, and contacts.',
      },
      {
        label: 'Settings',
        path: '/business/settings',
        iconName: 'Settings',
        description: 'Notification and pooling preferences.',
      },
    ],
  },
  transporter: {
    role: 'transporter',
    portalName: 'Transporter Portal',
    subtitle: 'Fleet & Capacity Operations',
    navItems: [
      { label: 'Dashboard', path: '/transporter/dashboard', iconName: 'LayoutDashboard' },
      {
        label: 'Available Loads',
        path: '/transporter/loads',
        iconName: 'Layers',
        badge: 'Demo',
        description: 'Review pooled load opportunities matched to your vehicle capacities.',
      },
      {
        label: 'My Vehicles',
        path: '/transporter/vehicles',
        iconName: 'Truck',
        description: 'Fleetora-inspired vehicle cards, payload capacity, and readiness.',
      },
      {
        label: 'My Assignments',
        path: '/transporter/assignments',
        iconName: 'ClipboardCheck',
        description: 'Pending, accepted, active, and completed transport assignments.',
      },
      {
        label: 'Route & Load Plans',
        path: '/transporter/route-plans/pool-01',
        iconName: 'Route',
        description: 'Routerra-inspired stop sequence and cargo deck allocation view.',
      },
      {
        label: 'Earnings',
        path: '/transporter/earnings',
        iconName: 'Wallet',
        description: 'Trip payouts, pending settlements, and utilization metrics.',
      },
      {
        label: 'Notifications',
        path: '/transporter/notifications',
        iconName: 'Bell',
        description: 'Load match alerts and assignment confirmations.',
      },
      {
        label: 'Transporter Profile',
        path: '/transporter/profile',
        iconName: 'Building2',
        description: 'Manage fleet agency identity, operating corridors, and contact info.',
      },
      {
        label: 'Settings',
        path: '/transporter/settings',
        iconName: 'Settings',
        description: 'Fleet availability defaults and account preferences.',
      },
    ],
  },
  driver: {
    role: 'driver',
    portalName: 'Driver Portal',
    subtitle: 'Mobile Route Execution',
    navItems: [
      { label: 'Dashboard', path: '/driver/dashboard', iconName: 'LayoutDashboard' },
      {
        label: 'Assigned Trips',
        path: '/driver/trips',
        iconName: 'Truck',
        description: 'View today’s assigned pooled and solo transport runs.',
      },
      {
        label: 'Navigation',
        path: '/driver/navigation/trip-01',
        iconName: 'Navigation',
        description: 'Ordered pickup and delivery stops with corridor directions.',
      },
      {
        label: 'Pickup / Delivery',
        path: '/driver/trips/trip-01',
        iconName: 'ClipboardCheck',
        description: 'Confirm arrivals, cargo loading, and proof of delivery.',
      },
      {
        label: 'Trip History',
        path: '/driver/history',
        iconName: 'History',
        description: 'Completed corridor runs and delivery records.',
      },
      {
        label: 'Profile',
        path: '/driver/profile',
        iconName: 'User',
        description: 'Driver license, assigned vehicle, and contact details.',
      },
    ],
  },
  admin: {
    role: 'admin',
    portalName: 'Admin Portal',
    subtitle: 'Network & Optimization Control',
    navItems: [
      { label: 'Dashboard', path: '/admin/dashboard', iconName: 'LayoutDashboard' },
      {
        label: 'Users',
        path: '/admin/users',
        iconName: 'Users',
        description: 'Manage businesses, transporters, and drivers.',
      },
      {
        label: 'Verification',
        path: '/admin/verification',
        iconName: 'FileCheck2',
        description: 'Review business KYC, driver licenses, and vehicle documents.',
      },
      {
        label: 'Vehicles',
        path: '/admin/vehicles',
        iconName: 'Truck',
        description: 'Inspect registered commercial vehicles and capacity specs.',
      },
      {
        label: 'Shipments',
        path: '/admin/shipments',
        iconName: 'Package',
        description: 'Platform-wide shipment directory and status monitoring.',
      },
      {
        label: 'Pooling & Optimization',
        path: '/admin/pooling',
        iconName: 'Activity',
        description: 'Inspect proposed, confirmed, and rejected pooling groups.',
      },
      {
        label: 'Bookings',
        path: '/admin/bookings',
        iconName: 'CheckCircle2',
        description: 'Monitor confirmed bookings and transporter assignments.',
      },
      {
        label: 'Live Monitoring',
        path: '/admin/monitoring',
        iconName: 'Radar',
        description: 'Regional corridor map with active shipment previews.',
      },
      {
        label: 'Complaints',
        path: '/admin/complaints',
        iconName: 'MessageSquareWarning',
        description: 'Manage reported delays, cargo issues, and dispute resolution.',
      },
      {
        label: 'Notifications',
        path: '/admin/notifications',
        iconName: 'Bell',
        description: 'Broadcast operational announcements and alerts.',
      },
      {
        label: 'Analytics & Reports',
        path: '/admin/analytics',
        iconName: 'BarChart3',
        description: 'Corridor utilization, savings trends, and participation metrics.',
      },
      {
        label: 'System Settings',
        path: '/admin/settings',
        iconName: 'Settings',
        description: 'Platform rules, corridor hubs, and audit logs.',
      },
    ],
  },
};
