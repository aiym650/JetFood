import { RouterLink } from '@angular/router';
import { ChangeDetectorRef, Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Auth } from '../auth';
import { I18nService } from '../i18n/i18n.service';
import { PaymentRecord, Payments } from '../payments';

@Component({
  selector: 'app-payment-history',
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './payment-history.html',
  styleUrl: './payment-history.css',
})
export class PaymentHistoryPage implements OnInit {
  payments: PaymentRecord[] = [];
  searchTerm = '';
  statusFilter = '';
  methodFilter = '';
  currentUser: { role: string } | null = null;

  get filteredPayments(): PaymentRecord[] {
    const query = this.searchTerm.trim().toLowerCase();
    return this.payments.filter(p => {
      if (this.statusFilter && p.status !== this.statusFilter) return false;
      if (this.methodFilter && p.method !== this.methodFilter) return false;
      if (!query) return true;
      return [p.order_number, p.transaction_id, p.customer_name]
        .filter(Boolean)
        .some(val => String(val).toLowerCase().includes(query));
    });
  }
  loading = false;
  error = '';
  actionError = '';
  refundPaymentId: number | null = null;
  refundReason = '';
  refundAmount: number | null = null;
  private refundKey = '';
  saving = false;

  get canManage(): boolean {
    return ['admin', 'manager'].includes(this.currentUser?.role ?? '');
  }

  get canConfirmCash(): boolean {
    return ['admin', 'manager', 'delivery'].includes(this.currentUser?.role ?? '');
  }

  constructor(
    private paymentsService: Payments,
    private auth: Auth,
    private changeDetector: ChangeDetectorRef,
    public i18n: I18nService,
  ) {}

  ngOnInit(): void {
    this.currentUser = this.auth.getCurrentUser();
    this.loadPayments();
  }

  loadPayments(): void {
    this.loading = true;
    this.error = '';
    this.paymentsService.getPayments().subscribe({
      next: (payments) => {
        this.payments = payments;
        this.loading = false;
        this.changeDetector.markForCheck();
      },
      error: () => {
        this.error = this.i18n.t('paymentsLoadFailed');
        this.loading = false;
        this.changeDetector.markForCheck();
      },
    });
  }

  beginRefund(payment: PaymentRecord): void {
    this.refundPaymentId = payment.id;
    this.refundKey = crypto.randomUUID();
    this.refundAmount = null;
    this.refundReason = '';
    this.actionError = '';
  }

  submitRefund(paymentId: number): void {
    if (this.saving) return;
    if (!this.refundReason.trim()) {
      this.actionError = this.i18n.t('refundReasonRequired');
      return;
    }
    this.saving = true;
    this.actionError = '';
    this.paymentsService.refundPayment(paymentId, this.refundReason.trim(), this.refundAmount, this.refundKey).subscribe({
      next: () => {
        this.refundPaymentId = null;
        this.refundReason = '';
        this.saving = false;
        this.loadPayments();
      },
      error: () => {
        this.actionError = this.i18n.t('refundFailed');
        this.saving = false;
        this.changeDetector.markForCheck();
      },
    });
  }

  confirmCash(payment: PaymentRecord): void {
    this.saving = true;
    this.actionError = '';
    this.paymentsService.confirmCashPayment(payment.id).subscribe({
      next: () => {
        this.saving = false;
        this.loadPayments();
      },
      error: () => {
        this.actionError = this.i18n.t('paymentConfirmationFailed');
        this.saving = false;
        this.changeDetector.markForCheck();
      },
    });
  }

  paymentMethodLabel(method: string): string {
    return this.i18n.t(method === 'online' ? 'hostedPayment' : 'cashOnDelivery');
  }

  paymentStatusLabel(status: string): string {
    if (status === 'expired') return this.i18n.t('paymentExpired');
    if (status === 'partially_refunded') return this.i18n.t('paymentPartialRefund');
    return this.i18n.t(`paymentStatuses.${status}`);
  }

  paymentCardLabel(payment: PaymentRecord): string {
    if (!payment.card_brand || !payment.card_last4) return '';
    const brand = payment.card_brand === 'visa'
      ? 'Visa'
      : payment.card_brand === 'mastercard'
        ? 'Mastercard'
        : this.i18n.t('otherCard');
    return `${brand} **** ${payment.card_last4}`;
  }

  paymentFailureLabel(reason: string | null): string {
    if (reason === 'Card declined') return this.i18n.t('cardDeclined');
    if (reason === 'Insufficient funds') return this.i18n.t('insufficientFunds');
    return reason ?? '';
  }
}
