// THE DROP - clothes on a person.
#include "Body/TDWearComponent.h"

void UTDWearComponent::OnRegister()
{
	Super::OnRegister();
	Follow();
}

void UTDWearComponent::BeginPlay()
{
	Super::BeginPlay();
	Follow();
}

void UTDWearComponent::Follow()
{
	USkinnedMeshComponent* Body = Cast<USkinnedMeshComponent>(GetAttachParent());
	if (Body == nullptr || Body == this)
	{
		return;
	}
	if (LeaderPoseComponent.Get() != Body)
	{
		SetLeaderPoseComponent(Body, true);
	}
	bUseAttachParentBound = true;   // seen or not seen together with the body
	if (bHidesBody && Body->GetVisibleFlag())
	{
		Body->SetVisibility(false, false);
		Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	}
}
