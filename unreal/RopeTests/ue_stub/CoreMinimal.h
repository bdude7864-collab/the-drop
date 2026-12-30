// Minimal hand-written stand-ins for the UE types used by TDRopeComponent. Syntax check only:
// this proves the wrapper is valid C++, NOT that it matches the real UE 5.8 API.
#pragma once
#include <cmath>
#include <cstdint>
#include <vector>
#define UCLASS(...)
#define UPROPERTY(...)
#define UFUNCTION(...)
#define UENUM(...)
#define UMETA(...)
#define GENERATED_BODY() using Super = UActorComponent; // stub: only right for UActorComponent subclasses
#define THEDROP_API
#define TEXT(x) x
using int32 = int32_t; using uint8 = uint8_t;
struct FName { FName(const char* = "") {} };
using uint64 = unsigned long long;
inline const FName NAME_None{};
struct FString { FString() = default; FString(const char*) {} bool IsEmpty() const { return true; } };
struct TStatId {};
struct FVector { static double DistSquared(const FVector& A, const FVector& B) { return (A.X - B.X) * (A.X - B.X) + (A.Y - B.Y) * (A.Y - B.Y) + (A.Z - B.Z) * (A.Z - B.Z); }
  double X = 0, Y = 0, Z = 0;
  FVector() = default; FVector(double InX, double InY, double InZ) : X(InX), Y(InY), Z(InZ) {}
  FVector operator+(const FVector& O) const { return FVector(X + O.X, Y + O.Y, Z + O.Z); }
  FVector& operator+=(const FVector& O) { X += O.X; Y += O.Y; Z += O.Z; return *this; }
  FVector operator-(const FVector& O) const { return FVector(X - O.X, Y - O.Y, Z - O.Z); }
  template <typename T> FVector operator*(T S) const { return FVector(X * S, Y * S, Z * S); }
  FVector GetClampedToMaxSize(double M) const { double L = std::sqrt(X*X+Y*Y+Z*Z); return L > M ? FVector(X*M/L, Y*M/L, Z*M/L) : *this; }
  double Size() const { return std::sqrt(X*X+Y*Y+Z*Z); }
  double SizeSquared() const { return X*X+Y*Y+Z*Z; }
  bool IsNearlyZero(double T = 1e-4) const { return std::fabs(X) <= T && std::fabs(Y) <= T && std::fabs(Z) <= T; }
  FVector GetSafeNormal() const { double L = Size(); return L > 1e-8 ? FVector(X/L, Y/L, Z/L) : FVector(); }
  static double Dist(const FVector& A, const FVector& B) { return (A - B).Size(); }
  FVector operator/(double S) const { return FVector(X / S, Y / S, Z / S); }
  static const FVector ZeroVector;
  static const FVector UpVector, DownVector, RightVector, ForwardVector;
  static FVector CrossProduct(const FVector& A, const FVector& B) { return FVector(A.Y*B.Z-A.Z*B.Y, A.Z*B.X-A.X*B.Z, A.X*B.Y-A.Y*B.X); }
  FVector GetSafeNormal2D() const { double L = std::sqrt(X*X+Y*Y); return L > 1e-8 ? FVector(X/L, Y/L, 0) : FVector(); }
};
inline const FVector FVector::ZeroVector{};
inline const FVector FVector::UpVector{0, 0, 1};
inline const FVector FVector::DownVector{0, 0, -1};
inline const FVector FVector::RightVector{0, 1, 0};
inline const FVector FVector::ForwardVector{1, 0, 0};
struct FQuat {};
struct FRotator { double Pitch = 0, Yaw = 0, Roll = 0; FRotator() = default; FRotator(double P, double Y, double R) : Pitch(P), Yaw(Y), Roll(R) {} };
struct FTransform { FTransform() = default; FTransform(const FQuat&, const FVector&, const FVector&) {} FTransform(const FRotator&, const FVector&) {} static const FTransform Identity; };
inline const FTransform FTransform::Identity{};
struct FMatrix { FQuat ToQuat() const { return FQuat(); } };
struct FRotationMatrix { static FMatrix MakeFromZ(const FVector&) { return FMatrix(); } };
struct FMath { static double Sin(double A) { return std::sin(A); } static double Cos(double A) { return std::cos(A); } static double DegreesToRadians(double A) { return A * 0.017453292519943295; } template <typename T> static T Max(T A, T B) { return A > B ? A : B; } template <typename T> static T Min(T A, T B) { return A < B ? A : B; } template <typename T> static T Clamp(T V, T L, T H) { return V < L ? L : (V > H ? H : V); }
  template <typename T> static T Abs(T V) { return V < 0 ? -V : V; }
  static float FInterpTo(float C, float T, float Dt, float S) { return C + (T - C) * Clamp(Dt * S, 0.f, 1.f); }
  static float FRandRange(float A, float B) { return 0.5f * (A + B); }
  static double Exp(double A) { return std::exp(A); } static double Sqrt(double A) { return std::sqrt(A); } template <typename T> static T Lerp(const T& A, const T& B, double K) { return A + (B - A) * K; } };
struct FColor { uint8 R=0,G=0,B=0,A=255; FColor() = default; FColor(uint8 r, uint8 g, uint8 b) : R(r), G(g), B(b) {}
  static const FColor Cyan, Red, Yellow, Green, White, Blue, Magenta;
  static FColor MakeRedToGreenColorFromScalar(float) { return FColor(); } };
#define UE_ARRAY_COUNT(A) (sizeof(A) / sizeof((A)[0]))
template <typename T> class TArray { std::vector<T> V; public: void Init(const T& X, std::size_t N) { V.assign(N, X); }
  auto begin() { return V.begin(); } auto end() { return V.end(); } auto begin() const { return V.begin(); } auto end() const { return V.end(); }
  void Reset(int32 N = 0) { V.clear(); V.reserve(static_cast<size_t>(N)); } void Reserve(int32 N) { V.reserve(static_cast<size_t>(N)); } int32 Add(const T& I) { V.push_back(I); return static_cast<int32>(V.size()) - 1; }
  int32 Num() const { return static_cast<int32>(V.size()); } T& Last() { return V.back(); } const T& Last() const { return V.back(); } T& operator[](int32 I) { return V[static_cast<size_t>(I)]; } const T& operator[](int32 I) const { return V[static_cast<size_t>(I)]; } };
template <typename T> class TObjectPtr { T* P = nullptr; public: TObjectPtr() = default; TObjectPtr(T* In) : P(In) {}
  TObjectPtr& operator=(T* In) { P = In; return *this; } T* Get() const { return P; } T* operator->() const { return P; } operator T*() const { return P; } };
template <typename... A> struct TDynDelegate { void Broadcast(A...) const {} };
#define DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(Name, T1, N1) struct Name : TDynDelegate<T1> {};
#define DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(Name, T1, N1, T2, N2) struct Name : TDynDelegate<T1, T2> {};
class UObject { public: virtual ~UObject() = default; };
enum ELoadFlags : uint32_t { LOAD_None = 0, LOAD_NoWarn = 1, LOAD_Quiet = 2 };
template <typename T> T* NewObject(UObject*, const char* = "") { return nullptr; }
template <typename T> T* LoadObject(UObject*, const char*, const char* = nullptr, uint32_t = LOAD_None) { return nullptr; }
template <typename To, typename From> To* Cast(From* F) { return dynamic_cast<To*>(F); }
template <typename To, typename From> const To* Cast(const From* F) { return dynamic_cast<const To*>(F); }
