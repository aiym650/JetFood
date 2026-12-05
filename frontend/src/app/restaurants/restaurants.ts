import { ChangeDetectorRef, Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { FoodItem, FoodItemInput, Menu } from '../menu';
import { Restaurant, RestaurantInput, RestaurantSort, Restaurants } from '../restaurants';
import { Auth } from '../auth';
import { I18nService } from '../i18n/i18n.service';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-restaurants',
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './restaurants.html',
  styleUrl: './restaurants.css',
})
export class RestaurantsPage implements OnInit {
  search = '';
  cuisine = '';
  sortBy: RestaurantSort = 'name';
  category = '';
  get cuisines(): string[] { return [...new Set(this.restaurants.map(r => r.cuisine ?? '').filter(Boolean))]; }
  get filteredRestaurants(): Restaurant[] {
    const term = this.search.trim().toLocaleLowerCase();
    const filtered = this.restaurants.filter(r => (!this.cuisine || r.cuisine === this.cuisine)
      && [
        r.name,
        this.i18n.catalogLabel(r.name),
        r.description,
        this.i18n.catalogLabel(r.description),
        r.cuisine,
        this.i18n.catalogLabel(r.cuisine ?? ''),
        r.address,
        this.i18n.catalogLabel(r.address),
        ...(r.branches ?? []).map(branch => branch.address),
        ...(r.branches ?? []).map(branch => this.i18n.catalogLabel(branch.address)),
      ]
        .join(' ').toLocaleLowerCase().includes(term));
    const nameOrder = (left: Restaurant, right: Restaurant) => left.name.localeCompare(right.name, this.i18n.getCurrentLang());
    if (this.sortBy === 'rating') {
      return filtered.sort((left, right) => {
        const leftRating = left.reviews_count ? Number(left.avg_rating ?? 0) : -1;
        const rightRating = right.reviews_count ? Number(right.avg_rating ?? 0) : -1;
        return rightRating - leftRating || nameOrder(left, right);
      });
    }
    return filtered.sort(nameOrder);
  }
  get categories(): string[] { return [...new Set(this.menuItems.map(i => i.category))]; }
  get filteredMenu(): FoodItem[] { return this.menuItems.filter(i => !this.category || i.category === this.category); }
  cartNotice = '';

  addToCart(item: FoodItem): void {
    if (item.is_active === false || !this.selectedRestaurant?.is_active) return;
    const userId = this.currentUser?.id;
    const cartKey = userId && Number.isSafeInteger(userId) && userId > 0 ? `jetfood-cart-${userId}` : null;
    if (!cartKey) {
      this.router.navigate(['/dashboard'], { queryParams: { addItem: item.id } });
      return;
    }
    let cart: Array<{ itemId: number; quantity: number }> = [];
    try {
      const saved = localStorage.getItem(cartKey);
      const parsed = saved ? JSON.parse(saved) : [];
      if (Array.isArray(parsed)) {
        cart = parsed.filter(
          (line): line is { itemId: number; quantity: number } =>
            Boolean(line) && Number.isSafeInteger(line.itemId) && line.itemId > 0
            && Number.isSafeInteger(line.quantity) && line.quantity > 0,
        );
      }
    } catch {
      cart = [];
    }
    const restaurantMenuIds = new Set(this.menuItems.map(m => m.id));
    if (cart.length && !restaurantMenuIds.has(cart[0].itemId)) {
      cart = [];
    }
    const existing = cart.find(line => line.itemId === item.id);
    if (existing) existing.quantity = Math.min(50, existing.quantity + 1);
    else cart.push({ itemId: item.id, quantity: 1 });
    localStorage.setItem(cartKey, JSON.stringify(cart));
    this.cartNotice = `${this.i18n.t('addedToCartNotice')}: ${this.i18n.catalogLabel(item.name)}`;
    this.changeDetector.markForCheck();
  }
  currentUser: { role: string; id?: number } | null = null;
  restaurants: Restaurant[] = [];
  selectedRestaurant: Restaurant | null = null;
  menuItems: FoodItem[] = [];
  loading = false;
  menuLoading = false;
  saving = false;
  error = '';
  menuError = '';
  restaurantFormError = '';
  menuFormError = '';
  reviewRating: any = null;
  reviews: any[] = [];
  reviewsLoading = false;
  replyText: Record<number, string> = {};
  editingRestaurantId: number | null = null;
  editingMenuItemId: number | null = null;

  restaurantForm = this.emptyRestaurantForm();
  menuForm = this.emptyMenuForm();

  readonly weekdays = [
    { value: 0, key: 'monday' },
    { value: 1, key: 'tuesday' },
    { value: 2, key: 'wednesday' },
    { value: 3, key: 'thursday' },
    { value: 4, key: 'friday' },
    { value: 5, key: 'saturday' },
    { value: 6, key: 'sunday' },
  ];

  get canManage(): boolean {
    return this.selectedRestaurant ? this.canManageRestaurant(this.selectedRestaurant)
      : ['admin', 'manager'].includes(this.currentUser?.role ?? '');
  }

  canManageRestaurant(restaurant: Restaurant): boolean {
    return this.currentUser?.role === 'admin'
      || (this.currentUser?.role === 'manager' && restaurant.owner != null && restaurant.owner === this.currentUser.id);
  }

  constructor(
    private restaurantsService: Restaurants,
    private menuService: Menu,
    private auth: Auth,
    private changeDetector: ChangeDetectorRef,
    private route: ActivatedRoute,
    private router: Router,
    private http: HttpClient,
    public i18n: I18nService,
  ) {}

  ngOnInit(): void {
    this.currentUser = this.auth.getCurrentUser();
    this.route.paramMap.subscribe(params => {
      const restaurantId = Number(params.get('id'));
      if (!restaurantId) {
        this.selectedRestaurant = null;
        this.menuItems = [];
        return;
      }
      const restaurant = this.restaurants.find(item => item.id === restaurantId);
      if (restaurant) this.activateRestaurant(restaurant);
    });
    this.loadRestaurants();
  }

  loadRestaurants(): void {
    this.loading = true;
    this.error = '';
    this.restaurantsService.getRestaurants().subscribe({
      next: (restaurants) => {
        this.restaurants = restaurants;
        const restaurantId = Number(this.route.snapshot.paramMap.get('id'));
        const restaurant = restaurants.find(item => item.id === restaurantId) ?? null;
        if (restaurant) this.activateRestaurant(restaurant);
        else this.selectedRestaurant = null;
        this.loading = false;
        this.changeDetector.markForCheck();
      },
      error: () => {
        this.error = this.i18n.t('restaurantsLoadFailed');
        this.loading = false;
        this.changeDetector.markForCheck();
      },
    });
  }

  selectRestaurant(restaurant: Restaurant): void {
    this.router.navigate(['/restaurants', restaurant.id]);
  }

  backToRestaurants(): void {
    this.router.navigate(['/restaurants']);
  }

  private activateRestaurant(restaurant: Restaurant): void {
    this.category = '';
    this.selectedRestaurant = restaurant;
    this.resetMenuForm();
    this.loadMenu(restaurant);
    this.loadReviews(restaurant.id);
  }

  loadReviews(restaurantId: number): void {
    this.reviewsLoading = true;
    this.http.get<any>(`http://localhost:8000/api/restaurants/${restaurantId}/rating`).subscribe({
      next: (rating) => { this.reviewRating = rating; },
    });
    this.http.get<any>(`http://localhost:8000/api/restaurants/${restaurantId}/reviews`).subscribe({
      next: (page) => {
        this.reviews = page.results ?? [];
        this.reviewsLoading = false;
        this.changeDetector.markForCheck();
      },
      error: () => { this.reviewsLoading = false; },
    });
  }

  submitReply(reviewId: number): void {
    const text = (this.replyText[reviewId] ?? '').trim();
    if (!text) return;
    this.http.post<any>(`http://localhost:8000/api/reviews/${reviewId}/reply`, { text }).subscribe({
      next: () => this.loadReviews(this.selectedRestaurant!.id),
    });
  }

  loadMenu(restaurant: Restaurant): void {
    this.menuLoading = true;
    this.menuError = '';
    this.menuItems = [];
    this.menuService.getItems(restaurant.id).subscribe({
      next: (items) => {
        this.menuItems = items;
        this.menuLoading = false;
        this.changeDetector.markForCheck();
      },
      error: () => {
        this.menuError = this.i18n.t('restaurantMenuLoadFailed');
        this.menuLoading = false;
        this.changeDetector.markForCheck();
      },
    });
  }

  toggleWorkingDay(day: number, checked: boolean): void {
    const days = new Set(this.restaurantForm.working_days);
    if (checked) days.add(day);
    else days.delete(day);
    this.restaurantForm.working_days = [...days].sort();
  }

  saveRestaurant(): void {
    this.restaurantFormError = '';
    const openingTime = (this.restaurantForm.opening_time ?? '').trim();
    const closingTime = (this.restaurantForm.closing_time ?? '').trim();
    if (Boolean(openingTime) !== Boolean(closingTime)) {
      this.restaurantFormError = this.i18n.t('scheduleRequiresBothTimes');
      return;
    }
    if (openingTime && this.restaurantForm.working_days.length === 0) {
      this.restaurantFormError = this.i18n.t('chooseWorkingDay');
      return;
    }

    this.saving = true;
    const input: RestaurantInput = {
      ...this.restaurantForm,
      opening_time: openingTime || null,
      closing_time: closingTime || null,
    };
    const request = this.editingRestaurantId
      ? this.restaurantsService.updateRestaurant(this.editingRestaurantId, input)
      : this.restaurantsService.createRestaurant(input);
    request.subscribe({
      next: (restaurant) => {
        this.resetRestaurantForm();
        this.loadRestaurants();
        this.saving = false;
        this.changeDetector.markForCheck();
      },
      error: () => {
        this.restaurantFormError = this.i18n.t('restaurantSaveFailed');
        this.saving = false;
        this.changeDetector.markForCheck();
      },
    });
  }

  editRestaurant(restaurant: Restaurant): void {
    this.editingRestaurantId = restaurant.id;
    this.restaurantForm = {
      name: restaurant.name,
      description: restaurant.description,
      cuisine: restaurant.cuisine ?? '',
      address: restaurant.address,
      phone: restaurant.phone,
      image_url: restaurant.image_url,
      opening_time: restaurant.opening_time?.slice(0, 5) ?? '',
      closing_time: restaurant.closing_time?.slice(0, 5) ?? '',
      working_days: [...restaurant.working_days],
      is_active: restaurant.is_active,
    };
  }

  deleteRestaurant(restaurant: Restaurant): void {
    if (!confirm(this.i18n.t('confirmDeleteRestaurant'))) return;
    this.restaurantsService.deleteRestaurant(restaurant.id).subscribe({
      next: () => {
        if (this.selectedRestaurant?.id === restaurant.id) {
          this.selectedRestaurant = null;
          this.menuItems = [];
        }
        this.loadRestaurants();
      },
      error: () => {
        this.error = this.i18n.t('restaurantDeleteFailed');
        this.changeDetector.markForCheck();
      },
    });
  }

  saveMenuItem(): void {
    if (!this.selectedRestaurant) return;
    this.menuFormError = '';
    this.saving = true;
    const input: FoodItemInput = {
      ...this.menuForm,
      price: Number(this.menuForm.price),
      restaurant: this.selectedRestaurant.id,
    };
    const request = this.editingMenuItemId
      ? this.menuService.updateItem(this.editingMenuItemId, input)
      : this.menuService.createItem(input);
    request.subscribe({
      next: () => {
        this.resetMenuForm();
        this.loadMenu(this.selectedRestaurant!);
        this.saving = false;
        this.changeDetector.markForCheck();
      },
      error: () => {
        this.menuFormError = this.i18n.t('menuItemSaveFailed');
        this.saving = false;
        this.changeDetector.markForCheck();
      },
    });
  }

  editMenuItem(item: FoodItem): void {
    this.editingMenuItemId = item.id;
    this.menuForm = {
      name: item.name,
      description: item.description,
      category: item.category,
      price: Number(item.price),
      image_url: item.image_url,
      is_active: item.is_active ?? true,
    };
  }

  deleteMenuItem(item: FoodItem): void {
    if (!confirm(this.i18n.t('confirmDeleteMenuItem'))) return;
    this.menuService.deleteItem(item.id).subscribe({
      next: () => this.selectedRestaurant && this.loadMenu(this.selectedRestaurant),
      error: () => {
        this.menuError = this.i18n.t('menuItemDeleteFailed');
        this.changeDetector.markForCheck();
      },
    });
  }

  resetRestaurantForm(): void {
    this.editingRestaurantId = null;
    this.restaurantForm = this.emptyRestaurantForm();
    this.restaurantFormError = '';
  }

  resetMenuForm(): void {
    this.editingMenuItemId = null;
    this.menuForm = this.emptyMenuForm();
    this.menuFormError = '';
  }

  private emptyRestaurantForm(): RestaurantInput {
    return {
      name: '',
      description: '',
      address: '',
      phone: '',
      image_url: '',
      opening_time: '09:00',
      closing_time: '21:00',
      working_days: [0, 1, 2, 3, 4, 5, 6],
      is_active: true,
    };
  }

  private emptyMenuForm(): Omit<FoodItemInput, 'restaurant'> {
    return {
      name: '',
      description: '',
      category: '',
      price: 0,
      image_url: '',
      is_active: true,
    };
  }
}
