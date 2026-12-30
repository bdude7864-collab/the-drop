// THE DROP - the game's type. See TDFonts.h.
#include "UI/TDFonts.h"

#include "Fonts/CompositeFont.h"
#include "HAL/FileManager.h"
#include "Misc/Paths.h"
#include "Misc/ScopeLock.h"
#include "Styling/CoreStyle.h"

namespace TDFontFiles
{
	// One composite font per file for the whole run, shared by every widget (and the loading screen's thread).
	FSlateFontInfo Load(const TCHAR* File, float Size, const char* Fallback)
	{
		static FCriticalSection Lock;
		static TMap<FString, TSharedPtr<const FCompositeFont>> Fonts;
		TSharedPtr<const FCompositeFont> Font;
		{
			FScopeLock Guard(&Lock);
			if (const TSharedPtr<const FCompositeFont>* Found = Fonts.Find(File))
			{
				Font = *Found;
			}
			else
			{
				const FString Path = FPaths::ProjectContentDir() / TEXT("Slate/Fonts") / File;
				if (IFileManager::Get().FileExists(*Path))
				{
					Font = MakeShared<FStandaloneCompositeFont>(NAME_None, Path, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
				}
				Fonts.Add(File, Font);
			}
		}
		if (Font.IsValid())
		{
			return FSlateFontInfo(Font, Size);
		}
		return FCoreStyle::GetDefaultFontStyle(Fallback, Size);
	}
}

FSlateFontInfo TDFonts::Title(float Size, int32 Tracking)
{
	FSlateFontInfo Font = TDFontFiles::Load(TEXT("Anton-Regular.ttf"), Size, "Bold");
	Font.LetterSpacing = Tracking;
	return Font;
}

FSlateFontInfo TDFonts::Mono(float Size, bool bBold, int32 Tracking)
{
	FSlateFontInfo Font = TDFontFiles::Load(bBold ? TEXT("AnonymousPro-Bold.ttf") : TEXT("AnonymousPro-Regular.ttf"), Size,
		bBold ? "Bold" : "Regular");
	Font.LetterSpacing = Tracking;
	return Font;
}

FSlateFontInfo TDFonts::Body(float Size, bool bItalic, bool bSemiBold)
{
	const TCHAR* File = bSemiBold ? TEXT("CrimsonText-SemiBold.ttf") : (bItalic ? TEXT("CrimsonText-Italic.ttf") : TEXT("CrimsonText-Regular.ttf"));
	return TDFontFiles::Load(File, Size, bItalic ? "Italic" : (bSemiBold ? "Bold" : "Regular"));
}

FSlateFontInfo TDFonts::Pencil(float Size)
{
	FSlateFontInfo Font = TDFontFiles::Load(TEXT("ReenieBeanie.ttf"), Size, "Regular");
	Font.LetterSpacing = 30;
	return Font;
}

FSlateFontInfo TDFonts::Quill(float Size)
{
	return TDFontFiles::Load(TEXT("HomemadeApple-Regular.ttf"), Size, "Italic");
}
