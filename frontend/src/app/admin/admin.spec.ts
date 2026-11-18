import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap } from '@angular/router';
import { HttpClient } from '@angular/common/http';
import { of } from 'rxjs';
import { vi } from 'vitest';

import { Auth } from '../auth';
import { I18nService } from '../i18n/i18n.service';
import { AdminComponent } from './admin';

describe('AdminComponent review access', () => {
  let fixture: ComponentFixture<AdminComponent>;
  let role: string;
  const reviewPage = {
    count: 4,
    next: 'http://localhost:8000/api/admin/reviews?page=2',
    previous: null,
    results: [
      { id: 1, user_name: 'customer', overall_rating: 5, comment: 'Published review', status: 'published' },
      { id: 2, user_name: 'customer', overall_rating: 4, comment: 'Pending review', status: 'pending_moderation', updated_at: 'now' },
      { id: 3, user_name: 'customer', overall_rating: 3, comment: 'Hidden review', status: 'hidden' },
    ],
  };
  const oldReviewPage = {
    count: 4,
    next: null,
    previous: 'http://localhost:8000/api/admin/reviews?page=1',
    results: [
      { id: 4, user_name: 'customer', overall_rating: 5, comment: 'Old review', status: 'published' },
    ],
  };
  const route = { snapshot: { queryParamMap: convertToParamMap({}) } };
  const http = {
    get: vi.fn((url: string) => {
      if (url.includes('review_id=')) {
        return of({ count: 1, next: null, previous: null, results: [reviewPage.results[1]] });
      }
      if (url.includes('page=2')) return of(oldReviewPage);
      return of(url.endsWith('/api/admin/reviews') ? reviewPage : { results: [] });
    }),
    patch: vi.fn(() => of({})),
    post: vi.fn(() => of({})),
    put: vi.fn(() => of({})),
    delete: vi.fn(() => of({})),
  };

  beforeEach(async () => {
    role = 'manager';
    vi.clearAllMocks();
    await TestBed.configureTestingModule({
      imports: [AdminComponent],
      providers: [
        { provide: HttpClient, useValue: http },
        { provide: Auth, useValue: { getCurrentUser: () => ({ role }) } },
        { provide: ActivatedRoute, useValue: route },
      ],
    }).compileComponents();
    route.snapshot.queryParamMap = convertToParamMap({});
    TestBed.inject(I18nService).setLanguage('en');
  });

  function render(): ComponentFixture<AdminComponent> {
    const componentFixture = TestBed.createComponent(AdminComponent);
    componentFixture.detectChanges();
    return componentFixture;
  }

  it('loads all review statuses for managers without exposing admin actions', () => {
    fixture = render();

    expect(http.get).toHaveBeenCalledWith('http://localhost:8000/api/admin/reviews');
    expect(http.get).not.toHaveBeenCalledWith('http://localhost:8000/api/auth/users/');
    expect(fixture.nativeElement.textContent).toContain('Published review');
    expect(fixture.nativeElement.textContent).toContain('Pending review');
    expect(fixture.nativeElement.textContent).toContain('Hidden review');
    expect(fixture.nativeElement.textContent).not.toContain('Create user');
    const managerButtons = Array.from(fixture.nativeElement.querySelectorAll('button')) as HTMLButtonElement[];
    expect(managerButtons).toHaveLength(1);
    expect(managerButtons.map(button => button.textContent).join(' ')).not.toContain('Publish');
    expect(managerButtons.map(button => button.textContent).join(' ')).not.toContain('Hide');

    fixture.componentInstance.setReviewStatus(2, 'published');
    expect(http.patch).not.toHaveBeenCalled();

    fixture.nativeElement.querySelector('button')?.click();
    fixture.detectChanges();
    expect(http.get).toHaveBeenCalledWith('http://localhost:8000/api/admin/reviews?page=2');
    expect(fixture.nativeElement.textContent).toContain('Old review');
  });

  it('opens a specific review from its notification link for managers', () => {
    route.snapshot.queryParamMap = convertToParamMap({ reviewId: '2' });
    fixture = render();

    expect(http.get).toHaveBeenCalledWith('http://localhost:8000/api/admin/reviews?review_id=2');
    expect(fixture.nativeElement.textContent).toContain('Pending review');
    expect(fixture.nativeElement.textContent).not.toContain('Published review');
  });

  it('keeps moderation actions available to administrators only for pending reviews', () => {
    role = 'admin';
    fixture = render();

    expect(http.get).toHaveBeenCalledWith('http://localhost:8000/api/auth/users/');
    const pendingReview = fixture.nativeElement.querySelectorAll('.review-card')[1] as HTMLElement;
    expect(pendingReview.textContent).toContain('Publish');
    expect(pendingReview.textContent).toContain('Hide');
    const publishedReview = fixture.nativeElement.querySelectorAll('.review-card')[0] as HTMLElement;
    expect(publishedReview.querySelectorAll('button')).toHaveLength(0);
  });
});
