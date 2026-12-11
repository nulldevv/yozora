#import "YZSplashController.h"
#import "YZMotion.h"
#import "YZCompat.h"
#import "YZTheme.h"

@implementation YZSplashController

+ (UIColor *)launchColor {
    return [UIColor colorWithRed:88.0f / 255 green:30.0f / 255 blue:118.0f / 255 alpha:1];
}

- (void)loadView {
    UIView *root = [[UIView alloc] initWithFrame:[[UIScreen mainScreen] bounds]];
    root.backgroundColor = [YZSplashController launchColor];
    self.view = root;
    [root release];
    _hero = [[UIImageView alloc] initWithImage:[YZTheme mascotImage:@"hero"]];
    _hero.contentMode = UIViewContentModeScaleAspectFit;
    [root addSubview:_hero];
    _name = [[UIImageView alloc] initWithImage:[YZTheme wordmarkWithHeight:30 color:[UIColor whiteColor]]];
    [root addSubview:_name];
}

- (void)dealloc {
    [_hero release];
    [_name release];
    [super dealloc];
}

- (void)viewDidLayoutSubviews {
    [super viewDidLayoutSubviews];
    CGSize size = self.view.bounds.size;
    CGFloat side = MIN(MAX(MIN(size.width, size.height) * 0.34f, (CGFloat)96), (CGFloat)200);
    _hero.bounds = CGRectMake(0, 0, side, side);
    _hero.center = CGPointMake(size.width / 2, size.height / 2 - 28);
    _name.center = CGPointMake(size.width / 2, CGRectGetMaxY(_hero.frame) + 16 + _name.bounds.size.height / 2);
}

// the sticker wobbles in and the name rises behind it, once
- (void)play {
    if (_played)
        return;
    _played = YES;
    YZMotionAnimateEnter(_hero, CGAffineTransformMakeScale(0.5f, 0.5f), 0, YOZORA_MOTION_WOBBLE, 0);
    [YZTheme animateEntranceOfView:_name offset:CGPointMake(0, 14) delay:0.08];
}

- (void)viewDidAppear:(BOOL)animated {
    [super viewDidAppear:animated];
    [self play];
}

- (UIInterfaceOrientation)preferredInterfaceOrientationForPresentation {
    return YZRootOrientation();
}

- (BOOL)shouldAutorotateToInterfaceOrientation:(UIInterfaceOrientation)orientation {
    (void)orientation;
    return YES;
}

- (void)fadeOutWithCompletion:(void (^)(void))completion {
    UIView *cover = [self.view retain];
    // keep the splash inside the rotating root until its fade ends
    cover.userInteractionEnabled = NO;
    [YZTheme animate:^{ cover.alpha = 0; } completion:^(BOOL finished) {
        (void)finished;
        [cover removeFromSuperview];
        [cover release];
        if (completion)
            completion();
    }];
}
@end
