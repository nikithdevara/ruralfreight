import { BrowserRouter, Link, Navigate, Route, Routes } from 'react-router-dom';
import { EmptyState } from '@/components/common/EmptyState';
import { PageHeader } from '@/components/common/PageHeader';
import { RoutePlannerWorkspace } from '@/components/maps/RoutePlannerWorkspace';
import { Button } from '@/components/ui/button';
import { AdminLayout } from '@/layouts/AdminLayout';
import { BusinessLayout } from '@/layouts/BusinessLayout';
import { DriverLayout } from '@/layouts/DriverLayout';
import { PublicLayout } from '@/layouts/PublicLayout';
import { TransporterLayout } from '@/layouts/TransporterLayout';
import { AdminAnalyticsPage } from '@/pages/admin/AdminAnalyticsPage';
import { AdminBookingsPage } from '@/pages/admin/AdminBookingsPage';
import { AdminComplaintsPage } from '@/pages/admin/AdminComplaintsPage';
import { AdminDashboardPage } from '@/pages/admin/AdminDashboardPage';
import { AdminLiveMonitoringPage } from '@/pages/admin/AdminLiveMonitoringPage';
import { AdminPoolingPage } from '@/pages/admin/AdminPoolingPage';
import { AdminSettingsPage } from '@/pages/admin/AdminSettingsPage';
import { AdminShipmentsPage } from '@/pages/admin/AdminShipmentsPage';
import { AdminUsersPage } from '@/pages/admin/AdminUsersPage';
import { AdminVehiclesPage } from '@/pages/admin/AdminVehiclesPage';
import { AdminVerificationPage } from '@/pages/admin/AdminVerificationPage';
import { BookingsPage } from '@/pages/business/BookingsPage';
import { BusinessDashboardPage } from '@/pages/business/BusinessDashboardPage';
import { CompatibleShipmentsPage } from '@/pages/business/CompatibleShipmentsPage';
import { CostComparisonPage } from '@/pages/business/CostComparisonPage';
import { CreateShipmentPage } from '@/pages/business/CreateShipmentPage';
import { DeliveryHistoryPage } from '@/pages/business/DeliveryHistoryPage';
import { OptimizedRoutePage } from '@/pages/business/OptimizedRoutePage';
import { PoolingProposalDetailPage } from '@/pages/business/PoolingProposalDetailPage';
import { PoolingProposalsPage } from '@/pages/business/PoolingProposalsPage';
import { ShipmentDetailsPage } from '@/pages/business/ShipmentDetailsPage';
import { ShipmentsPage } from '@/pages/business/ShipmentsPage';
import { TrackingPage } from '@/pages/business/TrackingPage';
import { DriverDashboardPage } from '@/pages/driver/DriverDashboardPage';
import { DriverHistoryPage } from '@/pages/driver/DriverHistoryPage';
import { DriverLoginPage } from '@/pages/driver/DriverLoginPage';
import { DriverTripDetailPage } from '@/pages/driver/DriverTripDetailPage';
import { DriverTripsPage } from '@/pages/driver/DriverTripsPage';
import { AboutPage } from '@/pages/public/AboutPage';
import { ContactPage } from '@/pages/public/ContactPage';
import { FeaturesPage } from '@/pages/public/FeaturesPage';
import { ForgotPasswordPage } from '@/pages/public/ForgotPasswordPage';
import { HowItWorksPage } from '@/pages/public/HowItWorksPage';
import { LandingPage } from '@/pages/public/LandingPage';
import { LoginPage } from '@/pages/public/LoginPage';
import { RegisterPage } from '@/pages/public/RegisterPage';
import { NotificationsCenterPage } from '@/pages/shared/NotificationsCenterPage';
import { ProfileSettingsPage } from '@/pages/shared/ProfileSettingsPage';
import { AddVehiclePage } from '@/pages/transporter/AddVehiclePage';
import { AssignmentDetailPage } from '@/pages/transporter/AssignmentDetailPage';
import { AssignmentsPage } from '@/pages/transporter/AssignmentsPage';
import { AvailableLoadsPage } from '@/pages/transporter/AvailableLoadsPage';
import { EarningsPage } from '@/pages/transporter/EarningsPage';
import { LoadProposalDetailPage } from '@/pages/transporter/LoadProposalDetailPage';
import { TransporterDashboardPage } from '@/pages/transporter/TransporterDashboardPage';
import { VehiclesPage } from '@/pages/transporter/VehiclesPage';
import { Compass } from 'lucide-react';
import { RoleGuard } from './RoleGuard';

export function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<PublicLayout />}>
          <Route path="/" element={<LandingPage />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="/how-it-works" element={<HowItWorksPage />} />
          <Route path="/features" element={<FeaturesPage />} />
          <Route path="/contact" element={<ContactPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route
            path="*"
            element={
              <div className="mx-auto max-w-lg px-4 py-16">
                <EmptyState
                  icon={Compass}
                  title="Page Not Found"
                  description="The requested RuralFreight route does not exist."
                  action={
                    <Button size="sm" asChild>
                      <Link to="/">Return Home</Link>
                    </Button>
                  }
                />
              </div>
            }
          />
        </Route>

        <Route path="/driver/login" element={<DriverLoginPage />} />

        <Route path="/business" element={<RoleGuard allowedRole="business" />}>
          <Route element={<BusinessLayout />}>
            <Route index element={<Navigate to="dashboard" replace />} />
            <Route path="dashboard" element={<BusinessDashboardPage />} />
            <Route path="shipments" element={<ShipmentsPage />} />
            <Route path="shipments/new" element={<CreateShipmentPage />} />
            <Route path="shipments/:id" element={<ShipmentDetailsPage />} />
            <Route path="compatible-shipments" element={<CompatibleShipmentsPage />} />
            <Route path="pooling" element={<PoolingProposalsPage />} />
            <Route path="pooling/:id" element={<PoolingProposalDetailPage />} />
            <Route path="routes/:id" element={<OptimizedRoutePage />} />
            <Route path="cost-comparison/:id" element={<CostComparisonPage />} />
            <Route path="bookings" element={<BookingsPage />} />
            <Route path="tracking/:id" element={<TrackingPage />} />
            <Route path="history" element={<DeliveryHistoryPage />} />
            <Route path="notifications" element={<NotificationsCenterPage role="business" />} />
            <Route path="profile" element={<ProfileSettingsPage mode="profile" />} />
            <Route path="settings" element={<ProfileSettingsPage mode="settings" />} />
            <Route path="*" element={<Navigate to="dashboard" replace />} />
          </Route>
        </Route>

        <Route path="/transporter" element={<RoleGuard allowedRole="transporter" />}>
          <Route element={<TransporterLayout />}>
            <Route index element={<Navigate to="dashboard" replace />} />
            <Route path="dashboard" element={<TransporterDashboardPage />} />
            <Route path="vehicles" element={<VehiclesPage />} />
            <Route path="vehicles/new" element={<AddVehiclePage />} />
            <Route path="loads" element={<AvailableLoadsPage />} />
            <Route path="loads/:id" element={<LoadProposalDetailPage />} />
            <Route path="route-plans/:id" element={<LoadProposalDetailPage />} />
            <Route path="assignments" element={<AssignmentsPage />} />
            <Route path="assignments/:id" element={<AssignmentDetailPage />} />
            <Route path="earnings" element={<EarningsPage />} />
            <Route path="notifications" element={<NotificationsCenterPage role="transporter" />} />
            <Route path="profile" element={<ProfileSettingsPage mode="profile" />} />
            <Route path="settings" element={<ProfileSettingsPage mode="settings" />} />
            <Route path="*" element={<Navigate to="dashboard" replace />} />
          </Route>
        </Route>

        <Route path="/driver" element={<RoleGuard allowedRole="driver" />}>
          <Route element={<DriverLayout />}>
            <Route index element={<Navigate to="dashboard" replace />} />
            <Route path="dashboard" element={<DriverDashboardPage />} />
            <Route path="trips" element={<DriverTripsPage />} />
            <Route path="trips/:id" element={<DriverTripDetailPage />} />
            <Route
              path="navigation/:id"
              element={
                <div className="space-y-4">
                  <PageHeader
                    title="Route Navigation (Demo)"
                    description="Ordered pickup and delivery stops on OpenStreetMap."
                  />
                  <RoutePlannerWorkspace routeId="pool-01" />
                </div>
              }
            />
            <Route path="history" element={<DriverHistoryPage />} />
            <Route path="profile" element={<ProfileSettingsPage mode="profile" />} />
            <Route path="*" element={<Navigate to="dashboard" replace />} />
          </Route>
        </Route>

        <Route path="/admin" element={<RoleGuard allowedRole="admin" />}>
          <Route element={<AdminLayout />}>
            <Route index element={<Navigate to="dashboard" replace />} />
            <Route path="dashboard" element={<AdminDashboardPage />} />
            <Route path="users" element={<AdminUsersPage />} />
            <Route path="verification" element={<AdminVerificationPage />} />
            <Route path="vehicles" element={<AdminVehiclesPage />} />
            <Route path="shipments" element={<AdminShipmentsPage />} />
            <Route path="pooling" element={<AdminPoolingPage />} />
            <Route path="bookings" element={<AdminBookingsPage />} />
            <Route path="monitoring" element={<AdminLiveMonitoringPage />} />
            <Route path="complaints" element={<AdminComplaintsPage />} />
            <Route path="notifications" element={<NotificationsCenterPage />} />
            <Route path="analytics" element={<AdminAnalyticsPage />} />
            <Route path="settings" element={<AdminSettingsPage />} />
            <Route path="*" element={<Navigate to="dashboard" replace />} />
          </Route>
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
